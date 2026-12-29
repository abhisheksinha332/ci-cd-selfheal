from app.core.config import get_settings


VALID_TRANSITIONS = {
    "DETECTED": {"ANALYZING", "ESCALATED"},
    "ANALYZING": {"ANALYZED", "ESCALATED"},
    "ANALYZED": {"AWAITING_APPROVAL", "APPROVED", "ESCALATED"},
    "AWAITING_APPROVAL": {"APPROVED", "ESCALATED"},
    "APPROVED": {"RECOVERY_IN_PROGRESS", "ESCALATED"},
    "RECOVERY_IN_PROGRESS": {"VERIFYING", "RECOVERY_FAILED", "ESCALATED"},
    "VERIFYING": {"RECOVERED", "RECOVERY_FAILED", "ESCALATED"},
    "RECOVERED": set(),
    "RECOVERY_FAILED": {"AWAITING_APPROVAL", "ESCALATED"},
    "ESCALATED": set(),
}


def transition(current: str, next_state: str) -> bool:
    return next_state in VALID_TRANSITIONS.get(current, set())


def evaluate(action: str, retry_count: int) -> dict:
    settings = get_settings()
    allowed = action in {"retry_pipeline", "retry_failed_job", "queue_pipeline"}
    return {
        "allowed": allowed,
        "requires_approval": True,
        "reason": "Manual approval is required. Automatic recovery is disabled." if allowed else "Action is unsupported or unsafe.",
        "retry_count": retry_count,
        "max_attempts": settings.max_recovery_attempts,
    }
