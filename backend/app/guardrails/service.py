"""Unified GuardrailsService coordinating input and output validation."""

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.guardrails.audit_logger import log_guardrail_checks
from app.guardrails.hallucination import HallucinationChecker
from app.guardrails.pii_guard import PIIGuard
from app.guardrails.prompt_injection import PromptInjectionDetector
from app.schemas.guardrails import GuardrailAction, GuardrailCheckResult, GuardrailPipelineResult


def _aggregate_action(checks: list[GuardrailCheckResult]) -> GuardrailAction:
    if any(c.action == "blocked" for c in checks):
        return "blocked"
    if any(c.action == "redacted" for c in checks):
        return "redacted"
    return "allowed"


class GuardrailsService:
    """Runs input and output guardrail pipelines with PostgreSQL audit logging."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.injection_detector = PromptInjectionDetector()
        self.pii_guard = PIIGuard()
        self.hallucination_checker = HallucinationChecker()

    def validate_input(
        self,
        query: str,
        *,
        request_id: str,
        db: Session | None = None,
    ) -> GuardrailPipelineResult:
        """Validate and sanitize an incoming user query."""
        cleaned = query.strip()
        checks: list[GuardrailCheckResult] = []

        if not cleaned or len(cleaned) > 4000:
            length_check = GuardrailCheckResult(
                passed=False,
                action="blocked",
                guardrail_type="input_validation",
                sanitized_text="",
                reasons=["Query must be between 1 and 4000 characters."],
            )
            checks.append(length_check)
            log_guardrail_checks(db, request_id=request_id, stage="input", checks=checks)
            return GuardrailPipelineResult(
                passed=False, action="blocked", sanitized_text="", checks=checks
            )

        if self.settings.ENABLE_PROMPT_INJECTION_CHECK:
            inj = self.injection_detector.check(cleaned)
            checks.append(inj)
            if not inj.passed:
                log_guardrail_checks(db, request_id=request_id, stage="input", checks=checks)
                return GuardrailPipelineResult(
                    passed=False, action="blocked", sanitized_text="", checks=checks
                )

        if self.settings.ENABLE_PII_REDACTION:
            pii = self.pii_guard.check(cleaned)
            checks.append(pii)
            cleaned = pii.sanitized_text

        log_guardrail_checks(db, request_id=request_id, stage="input", checks=checks)
        return GuardrailPipelineResult(
            passed=True,
            action=_aggregate_action(checks),
            sanitized_text=cleaned,
            checks=checks,
        )

    def validate_output(
        self,
        answer: str,
        contexts: list[str],
        *,
        request_id: str,
        db: Session | None = None,
    ) -> GuardrailPipelineResult:
        """Validate LLM output for PII leakage and hallucination/groundedness."""
        cleaned = answer
        checks: list[GuardrailCheckResult] = []

        if self.settings.ENABLE_PII_REDACTION:
            pii = self.pii_guard.check(cleaned)
            checks.append(pii)
            cleaned = pii.sanitized_text

        if self.settings.ENABLE_HALLUCINATION_CHECK:
            hallucination = self.hallucination_checker.check(cleaned, contexts)
            checks.append(hallucination)
            if not hallucination.passed:
                log_guardrail_checks(db, request_id=request_id, stage="output", checks=checks)
                return GuardrailPipelineResult(
                    passed=False, action="blocked", sanitized_text="", checks=checks
                )

        log_guardrail_checks(db, request_id=request_id, stage="output", checks=checks)
        return GuardrailPipelineResult(
            passed=True,
            action=_aggregate_action(checks),
            sanitized_text=cleaned,
            checks=checks,
        )
