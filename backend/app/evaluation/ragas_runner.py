"""RAGAS evaluation runner with deterministic offline fallback."""

import re
import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.models import EvaluationRun
from app.orchestration.graph import RAGOrchestrator
from app.schemas.evaluation import EvaluationRequest, EvaluationRunSummary, EvaluationSample
from app.schemas.rag import RAGQueryRequest

_WORD_RE = re.compile(r"[A-Za-z0-9_]{3,}")


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _WORD_RE.findall(text)}


def _safe_ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 4) if denominator > 0 else 0.0


class RAGASEvaluator:
    """Evaluates retrieval quality and answer faithfulness using RAGAS."""

    def __init__(
        self,
        orchestrator: RAGOrchestrator | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.orchestrator = orchestrator
        self.settings = settings or get_settings()

    def evaluate(
        self,
        request: EvaluationRequest,
        *,
        db: Session | None = None,
    ) -> EvaluationRunSummary:
        """Populate missing answers/contexts via orchestrator, compute metrics, and persist."""
        prepared = [self._prepare_sample(s) for s in request.samples]

        scores, mode = self._run_ragas(prepared)
        if scores is None:
            scores = self._heuristic_scores(prepared)
            mode = "heuristic_fallback"

        run_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        meta = {"sample_count": len(prepared), "evaluation_mode": mode}

        if db is not None:
            record = EvaluationRun(
                id=run_id,
                dataset_name=request.dataset_name,
                context_precision=scores["context_precision"],
                context_recall=scores["context_recall"],
                faithfulness=scores["faithfulness"],
                answer_relevancy=scores["answer_relevancy"],
                metadata_json=meta,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return EvaluationRunSummary.model_validate(record)

        return EvaluationRunSummary(
            id=run_id,
            dataset_name=request.dataset_name,
            context_precision=scores["context_precision"],
            context_recall=scores["context_recall"],
            faithfulness=scores["faithfulness"],
            answer_relevancy=scores["answer_relevancy"],
            metadata_json=meta,
            created_at=now,
        )

    def _prepare_sample(self, sample: EvaluationSample) -> dict:
        answer = sample.answer
        contexts = sample.contexts
        if (answer is None or contexts is None) and self.orchestrator is not None:
            rag_res = self.orchestrator.run(RAGQueryRequest(query=sample.question))
            answer = answer or rag_res.answer
            contexts = contexts or [c.snippet for c in rag_res.citations]
        return {
            "question": sample.question,
            "ground_truth": sample.ground_truth,
            "answer": answer or "",
            "contexts": contexts or [],
        }

    def _run_ragas(self, samples: list[dict]) -> tuple[dict[str, float] | None, str]:
        if not self.settings.OPENAI_API_KEY:
            return None, "skipped"
        try:
            from datasets import Dataset
            from ragas import evaluate
            from ragas.metrics import (
                answer_relevancy,
                context_precision,
                context_recall,
                faithfulness,
            )

            dataset = Dataset.from_list(samples)
            result = evaluate(
                dataset=dataset,
                metrics=[context_precision, context_recall, faithfulness, answer_relevancy],
            )
            df = result.to_pandas()
            return (
                {
                    "context_precision": round(float(df["context_precision"].mean()), 4),
                    "context_recall": round(float(df["context_recall"].mean()), 4),
                    "faithfulness": round(float(df["faithfulness"].mean()), 4),
                    "answer_relevancy": round(float(df["answer_relevancy"].mean()), 4),
                },
                "ragas_llm",
            )
        except Exception:
            return None, "fallback"

    @staticmethod
    def _heuristic_scores(samples: list[dict]) -> dict[str, float]:
        precisions, recalls, faithfulness_scores, relevancies = [], [], [], []

        for s in samples:
            q_tok = _tokens(s["question"])
            gt_tok = _tokens(s["ground_truth"])
            ans_tok = _tokens(s["answer"])
            ctx_tok = _tokens(" ".join(s["contexts"]))

            precisions.append(_safe_ratio(len(ctx_tok & gt_tok), len(ctx_tok)))
            recalls.append(_safe_ratio(len(ctx_tok & gt_tok), len(gt_tok)))
            faithfulness_scores.append(_safe_ratio(len(ans_tok & ctx_tok), len(ans_tok)))
            relevancies.append(_safe_ratio(len(ans_tok & (q_tok | gt_tok)), len(q_tok | gt_tok)))

        n = max(1, len(samples))
        return {
            "context_precision": round(sum(precisions) / n, 4),
            "context_recall": round(sum(recalls) / n, 4),
            "faithfulness": round(sum(faithfulness_scores) / n, 4),
            "answer_relevancy": round(sum(relevancies) / n, 4),
        }
