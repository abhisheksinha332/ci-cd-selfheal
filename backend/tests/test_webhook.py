import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, Request

from app.api import routes
from app.core.state import AppState


def build_event(result):
    return {
        "eventType": "build.complete",
        "resource": {"id": 77, "result": result, "definition": {"id": 2, "name": "CI"}},
    }


@pytest.mark.parametrize("body", [b"", b"not json", b"[]"])
def test_webhook_rejects_invalid_body(monkeypatch, body):
    monkeypatch.setattr(routes, "get_settings", lambda: SimpleNamespace(azure_devops_webhook_secret=""))

    async def receive():
        return {"type": "http.request", "body": body}

    with pytest.raises(HTTPException) as error:
        asyncio.run(routes.webhook(Request({"type": "http", "headers": []}, receive)))
    assert error.value.status_code == 400


def test_build_events_track_incident_lifecycle(monkeypatch):
    state = AppState()
    monkeypatch.setattr(routes, "state", state)

    async def scenario():
        assert await routes.record_build_event(build_event("succeeded")) is None
        assert await routes.record_build_event(build_event("failed")) == "INC-77"
        await routes.record_build_event(build_event("failed"))
        assert (await state.incidents.get("INC-77"))["retry_count"] == 1
        await routes.record_build_event(build_event("succeeded"))
        assert (await state.incidents.get("INC-77"))["status"] == "RECOVERED"

    asyncio.run(scenario())
