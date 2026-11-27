"""PostgreSQL audit logger for guardrail decisions."""

from sqlalchemy.orm import Session

from app.db.models import GuardrailAuditLog
from app.schemas.guardrails import GuardrailCheckResult


def log_guardrail_checks(
    db: Session | None,
    *,
    request_id: str,
    stage: str,
    checks: list[GuardrailCheckResult],
) -> None:
    """Persist guardrail check outcomes to PostgreSQL when a session is provided."""
    if db is None or not checks:
        return

    for check in checks:
        db.add(
            GuardrailAuditLog(
                request_id=request_id,
                stage=stage,
                guardrail_type=check.guardrail_type,
                action_taken=check.action,
                details={
                    "passed": check.passed,
                    "reasons": check.reasons,
                    **check.details,
                },
            )
        )
    db.commit()
