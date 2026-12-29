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


def test_analysis_validation():
    analysis = Analysis.model_validate({
        "failure_category": "network_timeout",
        "root_cause": "Registry unavailable",
        "confidence": 0.8,
    })
    assert analysis.confidence == 0.8
