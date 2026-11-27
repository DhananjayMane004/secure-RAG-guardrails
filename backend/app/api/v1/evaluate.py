"""RAGAS evaluation API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_orchestrator
from app.core.config import get_settings
from app.db.models import EvaluationRun
from app.db.session import get_db
from app.evaluation.ragas_runner import RAGASEvaluator
from app.orchestration.graph import RAGOrchestrator
from app.schemas.evaluation import (
    EvaluationListResponse,
    EvaluationRequest,
    EvaluationRunSummary,
)

router = APIRouter(prefix="/evaluate", tags=["Evaluation"])


@router.post("", response_model=EvaluationRunSummary)
def run_evaluation(
    payload: EvaluationRequest,
    db: Session = Depends(get_db),
    orchestrator: RAGOrchestrator = Depends(get_orchestrator),
) -> EvaluationRunSummary:
    """Run RAGAS evaluation on a dataset and store metrics in PostgreSQL."""
    evaluator = RAGASEvaluator(orchestrator=orchestrator, settings=get_settings())
    return evaluator.evaluate(payload, db=db)


@router.get("", response_model=EvaluationListResponse)
def list_evaluation_runs(
    limit: int = 20,
    db: Session = Depends(get_db),
) -> EvaluationListResponse:
    """List recent RAGAS evaluation runs."""
    total = db.query(EvaluationRun).count()
    rows = (
        db.query(EvaluationRun)
        .order_by(EvaluationRun.created_at.desc())
        .limit(limit)
        .all()
    )
    return EvaluationListResponse(
        runs=[EvaluationRunSummary.model_validate(r) for r in rows],
        total=total,
    )
