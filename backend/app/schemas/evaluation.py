"""Pydantic schemas for RAGAS evaluation runs and golden datasets."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class EvaluationSample(BaseModel):
    """Single Q&A sample for RAGAS evaluation."""

    question: str = Field(..., min_length=1)
    ground_truth: str = Field(..., min_length=1)
    answer: str | None = None
    contexts: list[str] | None = None


class EvaluationRequest(BaseModel):
    """Request payload to execute an evaluation run."""

    dataset_name: str = Field(default="enterprise_golden", min_length=1, max_length=128)
    samples: list[EvaluationSample] = Field(..., min_length=1)


class EvaluationRunSummary(BaseModel):
    """Serialized RAGAS evaluation run."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    dataset_name: str
    context_precision: float | None = None
    context_recall: float | None = None
    faithfulness: float | None = None
    answer_relevancy: float | None = None
    metadata_json: dict = Field(default_factory=dict)
    created_at: datetime


class EvaluationListResponse(BaseModel):
    """Response payload for listing evaluation runs."""

    runs: list[EvaluationRunSummary]
    total: int
