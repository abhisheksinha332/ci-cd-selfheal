from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.state import state
from app.integrations.azure_devops import AzureDevOpsClient
from app.ai.groq_service import GroqService
from app.services.sanitizer import sanitize_log
from app.services.demo import demo_summary, demo_trends, demo_pipelines, DEMO_CATEGORIES
from app.schemas.models import Analysis, Incident
from app.healing.policy import evaluate, transition

router = APIRouter(prefix="/api/v1")
health_router = APIRouter()


@health_router.get("/health")
async def health():
    settings = get_settings()
    return {"status": "healthy", "demo_mode": settings.demo_mode, "database": "disabled"}


@router.get("/azure-devops/connection")
async def connection():
    settings = get_settings()
    if settings.demo_mode:
        return {"connected": True, "organization": "Demo Organization", "project": "Demo Project", "demo_mode": True}
    client = AzureDevOpsClient()
    if not client.configured:
        return {"connected": False, "organization": None, "project": settings.azure_devops_project or None, "demo_mode": False, "error": "Azure DevOps credentials are not configured"}
    try:
        data = await client.test_connection()
        return {"connected": True, "organization": data["organization"], "project": settings.azure_devops_project or None, "demo_mode": False}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Azure DevOps connection failed: {exc}") from exc


@router.post("/azure-devops/test-connection")
async def test_connection():
    settings = get_settings()
    if settings.demo_mode:
        return {"connected": True, "organization": "Demo Organization", "projects": ["Contoso"], "demo_mode": True}
    try:
        data = await AzureDevOpsClient().test_connection()
        return {"connected": True, "demo_mode": False, **data}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Azure DevOps connection failed: {exc}") from exc


@router.get("/azure-devops/projects")
async def projects():
    if get_settings().demo_mode:
        return [{"id": "demo-project", "name": "Contoso", "state": "wellFormed"}]
    try:
        return await AzureDevOpsClient().projects()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/azure-devops/pipelines")
async def pipelines():
    if get_settings().demo_mode:
        return demo_pipelines()
    try:
        return await AzureDevOpsClient().pipelines()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/azure-devops/pipeline-summaries")
async def pipeline_summaries():
    if get_settings().demo_mode:
        return demo_pipelines()
    try:
        return await AzureDevOpsClient().pipeline_summaries()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/azure-devops/pipelines/{pipeline_id}")
async def pipeline(pipeline_id: int):
    if get_settings().demo_mode:
        matches = [item for item in demo_pipelines() if item["id"] == pipeline_id]
        return matches[0] if matches else demo_pipelines()[0]
    try:
        return await AzureDevOpsClient().pipeline(pipeline_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/azure-devops/pipelines/{pipeline_id}/runs")
async def pipeline_runs(pipeline_id: int):
    if get_settings().demo_mode:
        return [
            {"id": 9000 + index, "pipeline_id": pipeline_id, "status": "completed", "result": "failed" if index == 0 else "succeeded", "branch": "refs/heads/main", "commit": f"demo{index}", "start_time": datetime.now(timezone.utc).isoformat()}
            for index in range(5)
        ]
    try:
        return await AzureDevOpsClient().runs(pipeline_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/azure-devops/runs/{run_id}")
async def run(run_id: int):
    if get_settings().demo_mode:
        return {"id": run_id, "name": f"Run {run_id}", "status": "completed", "result": "failed", "branch": "refs/heads/main"}
    try:
        return await AzureDevOpsClient().run(run_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/azure-devops/runs/{run_id}/logs")
async def run_logs(run_id: int):
    if get_settings().demo_mode:
        text = "##[error]npm ERR! network timeout while contacting registry.npmjs.org\n##[error]Process exited with code 1"
        return {"run_id": run_id, "logs": sanitize_log(text), "sanitized": True, "timeline": []}
    try:
        client = AzureDevOpsClient()
        records = (await client.timeline(run_id)).get("records", [])
        text = await client.logs(run_id, records)
        return {"run_id": run_id, "logs": sanitize_log(text), "sanitized": True, "timeline": records}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/monitoring/status")
async def monitoring_status():
    settings = get_settings()
    return {"enabled": state.monitoring["enabled"] or settings.monitoring_enabled, "interval_seconds": settings.polling_interval_seconds, "demo_mode": settings.demo_mode}


@router.post("/monitoring/start")
async def monitoring_start():
    state.monitoring = {"enabled": True, "started_at": datetime.now(timezone.utc).isoformat()}
    return await monitoring_status()


@router.post("/monitoring/stop")
async def monitoring_stop():
    state.monitoring = {"enabled": False, "started_at": None}
    return await monitoring_status()


@router.post("/ai/analyze")
async def ai_analyze(payload: dict):
    if get_settings().demo_mode:
        category = payload.get("category", "network_timeout")
        analysis = Analysis(
            failure_category=category,
            root_cause="A temporary dependency registry network timeout prevented package resolution.",
            explanation="The pipeline could not reach registry.npmjs.org before the package step timed out.",
            confidence=0.92,
            evidence=[{"source": "pipeline_log", "message": "network timeout while contacting registry.npmjs.org"}],
            recommended_actions=[{"action_type": "retry_pipeline", "description": "Retry after confirming registry availability.", "risk_level": "low", "requires_approval": True}],
            automation_candidate=True,
            verification_strategy="Confirm the subsequent run completes successfully.",
        )
        await state.analyses.set(str(payload.get("run_id", "demo")), analysis.model_dump())
        return analysis
    context = sanitize_log(str(payload.get("logs", "")))
    if not context:
        raise HTTPException(status_code=400, detail="Log context is required")
    try:
        analysis = await GroqService().analyze(context)
        await state.analyses.set(str(payload.get("run_id", "live")), analysis.model_dump())
        return analysis
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI analysis failed: {exc}") from exc


@router.post("/ai/explain")
@router.post("/ai/chat")
async def ai_chat(payload: dict):
    question = payload.get("message") or payload.get("question") or ""
    incidents = await state.incidents.values()
    context = "Available incident count: " + str(len(incidents))
    if get_settings().demo_mode:
        return {"answer": f"Based on the current demo session, {context.lower()}. This assistant cannot execute recovery actions.", "grounded": True}
    return {"answer": f"I can explain failures using pipeline data, but no live AI response was generated for: {question}. {context}.", "grounded": bool(incidents)}


@router.get("/incidents")
async def incidents():
    return await state.incidents.values()


@router.post("/incidents")
async def create_incident(payload: dict):
    incident_id = f"INC-{payload.get('run_id', 'demo')}"
    incident = Incident(
        id=incident_id,
        project=payload.get("project", "Contoso"),
        pipeline_id=int(payload.get("pipeline_id", 100)),
        pipeline_name=payload.get("pipeline_name", "Demo Pipeline"),
        run_id=int(payload.get("run_id", 9000)),
        timestamp=datetime.now(timezone.utc),
        timeline=[{"state": "DETECTED", "timestamp": datetime.now(timezone.utc).isoformat()}],
    )
    await state.incidents.set(incident_id, incident.model_dump())
    return incident


@router.get("/incidents/{incident_id}")
async def incident(incident_id: str):
    value = await state.incidents.get(incident_id)
    if not value:
        raise HTTPException(status_code=404, detail="Incident not found")
    return value


@router.post("/recoveries")
async def create_recovery(payload: dict):
    settings = get_settings()
    action = payload.get("action", "retry_pipeline")
    retry_count = int(payload.get("retry_count", 0))
    policy = evaluate(action, retry_count)
    if retry_count >= settings.max_recovery_attempts:
        policy["allowed"] = False
        policy["reason"] = "Maximum retry limit reached"
    recovery_id = f"REC-{payload.get('incident_id', 'demo')}"
    recovery = {
        "id": recovery_id,
        "incident_id": payload.get("incident_id"),
        "action": action,
        "status": "AWAITING_APPROVAL",
        "policy": policy,
        "demo_mode": settings.demo_mode,
        "timeline": [{"state": "AWAITING_APPROVAL", "timestamp": datetime.now(timezone.utc).isoformat()}],
    }
    await state.recoveries.set(recovery_id, recovery)
    return recovery


@router.get("/recoveries/{recovery_id}")
async def recovery(recovery_id: str):
    value = await state.recoveries.get(recovery_id)
    if not value:
        raise HTTPException(status_code=404, detail="Recovery not found")
    return value


@router.post("/recoveries/{recovery_id}/execute")
async def execute_recovery(recovery_id: str):
    recovery = await state.recoveries.get(recovery_id)
    if not recovery:
        raise HTTPException(status_code=404, detail="Recovery not found")
    if not recovery["policy"]["allowed"]:
        raise HTTPException(status_code=403, detail=recovery["policy"]["reason"])
    if get_settings().demo_mode:
        recovery["status"] = "RECOVERED"
        recovery["verified"] = True
        recovery["demo_mode"] = True
        recovery["timeline"].append({"state": "RECOVERED", "timestamp": datetime.now(timezone.utc).isoformat(), "message": "Simulated recovery completed"})
    else:
        if recovery["action"] != "retry_pipeline":
            raise HTTPException(status_code=403, detail="Only pipeline retry is enabled for live execution in this version")
        run_id = recovery["incident_id"].replace("INC-", "")
        try:
            result = await AzureDevOpsClient().retry_run(int(run_id))
            recovery["status"] = "VERIFYING"
            recovery["verified"] = False
            recovery["result_run_id"] = result.get("id")
            recovery["timeline"].append({"state": "VERIFYING", "timestamp": datetime.now(timezone.utc).isoformat(), "message": "Azure DevOps retry submitted; awaiting terminal result"})
        except Exception as exc:
            recovery["status"] = "RECOVERY_FAILED"
            recovery["verified"] = False
            recovery["error"] = str(exc)
            recovery["timeline"].append({"state": "RECOVERY_FAILED", "timestamp": datetime.now(timezone.utc).isoformat(), "message": "Azure DevOps retry failed"})
    await state.recoveries.set(recovery_id, recovery)
    return recovery


@router.get("/dashboard/summary")
async def dashboard_summary():
    if get_settings().demo_mode:
        return demo_summary()
    return {
        "total_pipelines": len(await state.values() if False else []),
        "successful_runs": 0,
        "failed_runs": len(await state.incidents.values()),
        "running_pipelines": 0,
        "active_failures": len(await state.incidents.values()),
        "ai_analyzed_failures": len(await state.analyses.values()),
        "recovery_attempts": len(await state.recoveries.values()),
        "verified_recoveries": 0,
        "session_scoped": True,
    }


@router.get("/dashboard/trends")
async def dashboard_trends():
    return demo_trends() if get_settings().demo_mode else []


@router.get("/dashboard/failure-categories")
async def failure_categories():
    if get_settings().demo_mode:
        return [{"category": category.replace("_", " ").title(), "count": 1} for category in DEMO_CATEGORIES]
    incidents = await state.incidents.values()
    counts: dict[str, int] = {}
    for incident in incidents:
        category = incident.get("failure_category", "unknown_failure")
        counts[category] = counts.get(category, 0) + 1
    return [{"category": key, "count": value} for key, value in counts.items()]


@router.post("/webhooks/azure-devops")
async def webhook(request: Request):
    settings = get_settings()
    secret = settings.azure_devops_webhook_secret
    if secret:
        supplied = request.headers.get(settings.azure_devops_webhook_header)
        if supplied != secret:
            raise HTTPException(status_code=401, detail="Invalid webhook credential")
    try:
        payload = await request.json()
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Request body must be a JSON object")
    event_id = str(payload.get("id") or payload.get("deliveryId") or "")
    if event_id:
        if await state.processed_webhooks.get(event_id):
            return {"accepted": True, "duplicate": True}
    incident_id = await record_build_event(payload)
    if event_id:
        await state.processed_webhooks.set(event_id, True)
    return JSONResponse({"accepted": True, "duplicate": False, "incident_id": incident_id}, status_code=202)


async def record_build_event(payload: dict) -> str | None:
    """Create or update an incident from an Azure DevOps "Build completed" event."""
    if payload.get("eventType") != "build.complete":
        return None
    build = payload.get("resource") or {}
    run_id = build.get("id")
    # Resource version 1.0 reports the outcome in "status", 2.0 in "result".
    result = str(build.get("result") or build.get("status") or "").lower()
    if not run_id:
        return None

    incident_id = f"INC-{run_id}"
    existing = await state.incidents.get(incident_id)
    now = datetime.now(timezone.utc)
    if result == "failed":
        if existing:
            # A retried build keeps its ID, so another failure counts against the retry limit.
            incident = {**existing, "status": "DETECTED", "retry_count": existing["retry_count"] + 1}
            incident["timeline"] = [*existing["timeline"], {"state": "DETECTED", "timestamp": now.isoformat()}]
        else:
            definition = build.get("definition") or {}
            incident = Incident(
                id=incident_id,
                project=(build.get("project") or {}).get("name") or get_settings().azure_devops_project or "Unknown",
                pipeline_id=definition.get("id") or 0,
                pipeline_name=definition.get("name") or "Unknown pipeline",
                run_id=run_id,
                branch=build.get("sourceBranch"),
                timestamp=now,
                timeline=[{"state": "DETECTED", "timestamp": now.isoformat()}],
            ).model_dump()
    elif result == "succeeded" and existing:
        incident = {**existing, "status": "RECOVERED"}
        incident["timeline"] = [*existing["timeline"], {"state": "RECOVERED", "timestamp": now.isoformat()}]
    else:
        return None

    await state.incidents.set(incident_id, incident)
    for client in list(state.websocket_clients):
        try:
            await client.send_json({"type": "incident", "id": incident_id})
        except Exception:
            state.websocket_clients.discard(client)
    return incident_id


@router.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    await websocket.accept()
    state.websocket_clients.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        state.websocket_clients.discard(websocket)
