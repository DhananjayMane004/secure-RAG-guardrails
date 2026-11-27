"""Guardrail audit log inspection endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.models import GuardrailAuditLog
from app.db.session import get_db
from app.schemas.api import GuardrailAuditItem, GuardrailAuditResponse

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("/guardrails", response_model=GuardrailAuditResponse)
def list_guardrail_logs(
    action: str | None = None,
    stage: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
) -> GuardrailAuditResponse:
    """List guardrail audit events with optional action or stage filters."""
    query = db.query(GuardrailAuditLog)
    if action:
        query = query.filter(GuardrailAuditLog.action_taken == action)
    if stage:
        query = query.filter(GuardrailAuditLog.stage == stage)

    total = query.count()
    rows = query.order_by(GuardrailAuditLog.created_at.desc()).limit(limit).all()
    return GuardrailAuditResponse(
        logs=[GuardrailAuditItem.model_validate(r) for r in rows],
        total=total,
    )
