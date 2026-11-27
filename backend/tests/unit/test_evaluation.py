"""Unit tests for RAGAS evaluation runner and /api/v1/evaluate endpoints."""

from app.core.config import Settings
from app.evaluation.ragas_runner import RAGASEvaluator
from app.schemas.evaluation import EvaluationRequest, EvaluationSample


def test_ragas_evaluator_offline_fallback():
    evaluator = RAGASEvaluator(settings=Settings(OPENAI_API_KEY=""))
    req = EvaluationRequest(
        dataset_name="security_golden",
        samples=[
            EvaluationSample(
                question="How often must API keys be rotated?",
                ground_truth="API keys must be rotated every 90 days.",
                answer="API keys must be rotated every 90 days.",
                contexts=["Security policy: API keys must be rotated every 90 days."],
            )
        ],
    )
    summary = evaluator.evaluate(req, db=None)
    assert summary.dataset_name == "security_golden"
    assert summary.faithfulness == 1.0
    assert summary.context_recall == 1.0
    assert summary.metadata_json["evaluation_mode"] == "heuristic_fallback"
