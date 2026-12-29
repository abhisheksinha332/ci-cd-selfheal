import asyncio
from types import SimpleNamespace

from app.integrations import azure_devops


def test_logs_returns_errors_and_failed_step_output():
    paths = []

    async def get(path, params=None):
        paths.append(path)
        return {"value": ["npm ERR! timeout"]}

    client = azure_devops.AzureDevOpsClient.__new__(azure_devops.AzureDevOpsClient)
    client.project = "P"
    client._get = get
    records = [
        {"name": "Build", "type": "Task", "result": "succeeded", "log": {"id": 1}},
        {"name": "Test", "type": "Task", "result": "failed", "log": {"id": 2},
         "issues": [{"type": "error", "message": "exit code 1"}]},
    ]

    text = asyncio.run(client.logs(456, records))

    assert paths == ["P/_apis/build/builds/456/logs/2"]
    assert text == "Test: exit code 1\n\nnpm ERR! timeout"


def test_retry_run_calls_azure_build_retry_endpoint(monkeypatch):
    request = {}

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"id": 456}

    class AsyncClient:
        def __init__(self, **kwargs):
            request["client_options"] = kwargs

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def patch(self, url, *, params, json):
            request.update(url=url, params=params, json=json)
            return Response()

    monkeypatch.setattr(azure_devops.httpx, "AsyncClient", AsyncClient)
    client = azure_devops.AzureDevOpsClient.__new__(azure_devops.AzureDevOpsClient)
    client.org_url = "https://dev.azure.com/example"
    client.project = "Example Project"
    client.api_version = "7.1"
    client.headers = {}

    result = asyncio.run(client.retry_run(456))

    assert result == {"id": 456}
    assert request["url"] == "https://dev.azure.com/example/Example Project/_apis/build/builds/456"
    assert request["params"] == {"retry": "true", "api-version": "7.1"}
    assert request["json"] == {"id": 456}
