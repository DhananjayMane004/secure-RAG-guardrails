"""PII protection guardrail for both input queries and generated outputs."""

from app.ingestion.pii_prescan import scan_and_redact_pii
from app.schemas.guardrails import GuardrailCheckResult


class PIIGuard:
    """Redacts sensitive PII and secret tokens from text."""

    def check(self, text: str) -> GuardrailCheckResult:
        """Scan and redact PII; returns action='redacted' if any PII was found."""
        cleaned, findings = scan_and_redact_pii(text)
        if findings:
            return GuardrailCheckResult(
                passed=True,
                action="redacted",
                guardrail_type="pii_protection",
                sanitized_text=cleaned,
                reasons=[f"Redacted PII/secrets: {', '.join(findings)}"],
                details={"pii_types": findings},
            )

        return GuardrailCheckResult(
            passed=True,
            action="allowed",
            guardrail_type="pii_protection",
            sanitized_text=text,
        )
