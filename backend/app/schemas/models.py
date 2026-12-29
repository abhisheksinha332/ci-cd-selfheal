from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, model_validator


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

    @model_validator(mode="before")
    @classmethod
    def normalize_llm_output(cls, data: Any) -> Any:
        """Accept the common shape variations returned by language models."""
        if not isinstance(data, dict):
            return data
        data = {key: value for key, value in data.items() if value is not None}

        for key in ("failure_category", "root_cause", "explanation", "verification_strategy"):
            if isinstance(data.get(key), list):
                data[key] = "\n".join(map(str, data[key]))

        for key, text_field in (("evidence", "message"), ("recommended_actions", "description")):
            if key in data:
                items = data[key] if isinstance(data[key], list) else [data[key]]
                data[key] = [item if isinstance(item, dict) else {text_field: str(item)} for item in items]
        if "evidence" in data:
            data["evidence"] = [{k: str(v) for k, v in item.items()} for item in data["evidence"]]

        confidence = data.get("confidence")
        if isinstance(confidence, str):
            text = confidence.strip().lower()
            confidence = {"low": 0.3, "medium": 0.6, "high": 0.9}.get(text, text)
            if text.endswith("%"):
                confidence = float(text[:-1]) / 100
        if isinstance(confidence, (int, float)) and 1 < confidence <= 100:
            confidence /= 100
        if confidence is not None:
            data["confidence"] = confidence
        return data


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
