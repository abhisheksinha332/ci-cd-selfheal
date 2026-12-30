import base64
from typing import Any

import httpx

from app.core.config import get_settings


class AzureDevOpsClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.org_url = settings.azure_devops_org_url.rstrip("/")
        self.project = settings.azure_devops_project
        self.api_version = settings.azure_devops_api_version
        token = settings.azure_devops_pat
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if token:
            encoded = base64.b64encode(f":{token}".encode()).decode()
            self.headers["Authorization"] = f"Basic {encoded}"

    @property
    def configured(self) -> bool:
        return bool(self.org_url and self.azure_devops_pat)

    @property
    def azure_devops_pat(self) -> str:
        return get_settings().azure_devops_pat

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        if not self.org_url or not self.azure_devops_pat:
            raise ValueError("Azure DevOps is not configured")
        query = {"api-version": self.api_version, **(params or {})}
        async with httpx.AsyncClient(timeout=20.0, headers=self.headers) as client:
            response = await client.get(f"{self.org_url}/{path.lstrip('/')}", params=query)
            response.raise_for_status()
            # A build that never started has no timeline and returns 204.
            return {} if response.status_code == 204 else response.json()

    async def test_connection(self) -> dict[str, Any]:
        data = await self._get("_apis/projects", {"$top": 100})
        projects = data.get("value", [])
        return {
            "organization": self.org_url.rsplit("/", 1)[-1],
            "project": self.project or None,
            "projects": projects,
            "count": len(projects),
        }

    async def projects(self) -> list[dict[str, Any]]:
        data = await self._get("_apis/projects", {"$top": 500})
        return data.get("value", [])

    async def pipelines(self) -> list[dict[str, Any]]:
        project = self.project
        if not project:
            projects = await self.projects()
            if not projects:
                return []
            project = projects[0]["name"]
        data = await self._get(f"{project}/_apis/pipelines", {"$top": 500})
        return data.get("value", [])

    async def pipeline_summaries(self) -> list[dict[str, Any]]:
        project = self.project
        if not project:
            projects = await self.projects()
            if not projects:
                return []
            project = projects[0]["name"]
        data = await self._get(
            f"{project}/_apis/build/definitions",
            {"$top": 500, "includeLatestBuilds": "true"},
        )
        summaries = []
        for definition in data.get("value", []):
            build = definition.get("latestBuild") or definition.get("latestCompletedBuild") or {}
            summaries.append({
                "id": definition["id"],
                "name": definition["name"],
                "project": (definition.get("project") or {}).get("name") or project,
                "latest_run": build.get("buildNumber") or build.get("id"),
                "status": (build.get("result") if build.get("result") not in (None, "none") else None) or build.get("status"),
                "start_time": build.get("startTime"),
                "finish_time": build.get("finishTime"),
            })
        return summaries

    async def pipeline(self, pipeline_id: int) -> dict[str, Any]:
        project = self.project or (await self.projects())[0]["name"]
        return await self._get(f"{project}/_apis/pipelines/{pipeline_id}")

    async def runs(self, pipeline_id: int, top: int = 50) -> list[dict[str, Any]]:
        project = self.project or (await self.projects())[0]["name"]
        # The Build API includes branch, commit and start time; the Pipelines runs API does not.
        data = await self._get(
            f"{project}/_apis/build/builds",
            {"definitions": pipeline_id, "$top": top, "queryOrder": "queueTimeDescending"},
        )
        return data.get("value", [])

    async def run(self, run_id: int) -> dict[str, Any]:
        project = self.project or (await self.projects())[0]["name"]
        return await self._get(f"{project}/_apis/pipelines/runs/{run_id}")

    async def timeline(self, run_id: int) -> dict[str, Any]:
        project = self.project or (await self.projects())[0]["name"]
        return await self._get(f"{project}/_apis/build/builds/{run_id}/Timeline")

    async def logs(self, run_id: int, records: list[dict[str, Any]]) -> str:
        """Return error messages followed by the log tails of failed steps (or the latest logs)."""
        project = self.project or (await self.projects())[0]["name"]
        base = f"{project}/_apis/build/builds/{run_id}/logs"
        errors = [
            f"{record.get('name')}: {issue.get('message')}"
            for record in records
            for issue in record.get("issues") or []
            if issue.get("type") == "error"
        ]
        log_ids = [
            record["log"]["id"]
            for record in records
            if record.get("result") == "failed" and record.get("type") == "Task" and record.get("log")
        ]
        if not log_ids:
            log_ids = [log["id"] for log in (await self._get(base)).get("value", [])]
        sections = ["\n".join(errors)] if errors else []
        for log_id in log_ids[-5:]:
            lines = (await self._get(f"{base}/{log_id}")).get("value", [])
            sections.append("\n".join(lines[-100:]))
        return "\n\n".join(sections)

    async def retry_run(self, run_id: int) -> dict[str, Any]:
        project = self.project or (await self.projects())[0]["name"]
        query = {"retry": "true", "api-version": self.api_version}
        async with httpx.AsyncClient(timeout=20.0, headers=self.headers) as client:
            response = await client.patch(
                f"{self.org_url}/{project}/_apis/build/builds/{run_id}",
                params=query,
                json={"id": run_id},
            )
            response.raise_for_status()
            return response.json()
