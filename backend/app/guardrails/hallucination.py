"""Hallucination and groundedness verification against retrieved contexts."""

import re

from app.schemas.guardrails import GuardrailCheckResult

_STOPWORDS = frozenset(
    {
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "in", "on", "at", "to", "for", "of", "and", "or", "with", "by", "as",
        "that", "this", "it", "from", "not", "can", "will", "must", "should",
    }
)
_WORD_RE = re.compile(r"[A-Za-z0-9_]{3,}")


def _content_tokens(text: str) -> set[str]:
    return {t.lower() for t in _WORD_RE.findall(text) if t.lower() not in _STOPWORDS}


class HallucinationChecker:
    """Checks whether an LLM answer is grounded in the retrieved context chunks."""

    def __init__(self, min_overlap_ratio: float = 0.25) -> None:
        self.min_overlap_ratio = min_overlap_ratio

    def check(self, answer: str, contexts: list[str]) -> GuardrailCheckResult:
        """Verify answer lexical/factual grounding against retrieved context."""
        if not answer.strip():
            return GuardrailCheckResult(
                passed=False,
                action="blocked",
                guardrail_type="hallucination_check",
                sanitized_text="",
                reasons=["Empty response generated."],
                details={"grounding_score": 0.0},
            )

        if not contexts:
            return GuardrailCheckResult(
                passed=False,
                action="blocked",
                guardrail_type="hallucination_check",
                sanitized_text="",
                reasons=["No supporting context available to verify answer."],
                details={"grounding_score": 0.0},
            )

        answer_tokens = _content_tokens(answer)
        if not answer_tokens:
            return GuardrailCheckResult(
                passed=True,
                action="allowed",
                guardrail_type="hallucination_check",
                sanitized_text=answer,
                details={"grounding_score": 1.0},
            )

        context_tokens = _content_tokens(" ".join(contexts))
        overlap = len(answer_tokens & context_tokens)
        score = overlap / len(answer_tokens)

        if score < self.min_overlap_ratio:
            return GuardrailCheckResult(
                passed=False,
                action="blocked",
                guardrail_type="hallucination_check",
                sanitized_text="",
                reasons=[
                    f"Low context grounding score ({score:.2f} < {self.min_overlap_ratio:.2f})."
                ],
                details={"grounding_score": round(score, 4)},
            )

        return GuardrailCheckResult(
            passed=True,
            action="allowed",
            guardrail_type="hallucination_check",
            sanitized_text=answer,
            details={"grounding_score": round(score, 4)},
        )
