import pytest
from app.services.sanitizer import sanitize_log
from app.healing.policy import evaluate, transition
from app.schemas.models import Analysis
from pydantic import ValidationError


def test_sanitizer_redacts_tokens():
    text = "Authorization: Bearer secret123 password=hunter2"
    sanitized = sanitize_log(text)
    assert "secret123" not in sanitized
    assert "hunter2" not in sanitized


def test_recovery_policy_requires_manual_approval():
    policy = evaluate("retry_pipeline", 0)
    assert policy["allowed"] is True
    assert policy["requires_approval"] is True


def test_retry_limit():
    policy = evaluate("retry_pipeline", 2)
    assert policy["retry_count"] == 2


def test_valid_state_transition():
    assert transition("DETECTED", "ANALYZING")
    assert not transition("RECOVERED", "DETECTED")


def test_analysis_accepts_llm_shape_variations():
    analysis = Analysis.model_validate({
        "confidence": "95%",
        "evidence": ["Java 8 is not preinstalled", {"line": 12}],
        "recommended_actions": "Use Java 17",
        "verification_strategy": ["Re-run", "Check logs"],
        "explanation": None,
    })
    assert analysis.confidence == 0.95
    assert analysis.evidence == [{"message": "Java 8 is not preinstalled"}, {"line": "12"}]
    assert analysis.recommended_actions == [{"description": "Use Java 17"}]
    assert analysis.verification_strategy == "Re-run\nCheck logs"


def test_analysis_validation():
    analysis = Analysis.model_validate({
        "failure_category": "network_timeout",
        "root_cause": "Registry unavailable",
        "confidence": 0.8,
    })
    assert analysis.confidence == 0.8
