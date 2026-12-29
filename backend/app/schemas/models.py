from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class ConnectionStatus(BaseModel):
    connected: bool
    organization: str | None = None
    project: str | None = None
    demo_mode: bool = False
    last_sync: datetime | None = None
    error: str | None = None


class Analysis(BaseModel):
    failure_category: str = "unknown_failure"
    root_cause: str = "Unable to determine the root cause."
    explanation: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[dict[str, str]] = Field(default_factory=list)
    recommended_actions: list[dict[str, Any]] = Field(default_factory=list)
    automation_candidate: bool = False
    verification_strategy: str = ""


class Incident(BaseModel):
    id: str
    project: str
    pipeline_id: int
    pipeline_name: str
    run_id: int
    status: str = "DETECTED"
    failure_category: str = "unknown_failure"
    branch: str | None = None
    timestamp: datetime
    retry_count: int = 0
    analysis: Analysis | None = None
    timeline: list[dict[str, Any]] = Field(default_factory=list)
