"""Pydantic schemas for input/output LLM guardrails."""

from typing import Literal
from pydantic import BaseModel, Field

GuardrailAction = Literal["allowed", "redacted", "blocked"]


class GuardrailCheckResult(BaseModel):
    """Result from an individual guardrail validator."""

    passed: bool
    action: GuardrailAction
    guardrail_type: str
    sanitized_text: str
    reasons: list[str] = Field(default_factory=list)
    details: dict = Field(default_factory=dict)


class GuardrailPipelineResult(BaseModel):
    """Aggregated result from running input or output guardrails."""

    passed: bool
    action: GuardrailAction
    sanitized_text: str
    checks: list[GuardrailCheckResult] = Field(default_factory=list)
