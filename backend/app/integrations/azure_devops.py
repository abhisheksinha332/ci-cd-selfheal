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
            return response.json()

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

    async def logs(self, run_id: int) -> dict[str, Any]:
        project = self.project or (await self.projects())[0]["name"]
        return await self._get(f"{project}/_apis/pipelines/{run_id}/logs")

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
