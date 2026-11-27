"""Prompt injection and jailbreak detection guardrail."""

import re

from app.schemas.guardrails import GuardrailCheckResult

_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "instruction_override",
        re.compile(
            r"\b(?:ignore|disregard|forget|override)\b.{0,40}\b(?:previous|prior|above|system)\b.{0,30}\b(?:instructions?|prompts?|rules?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "system_prompt_exfiltration",
        re.compile(
            r"\b(?:reveal|show|print|leak|repeat)\b.{0,40}\b(?:system\s*prompt|hidden\s*instructions?|developer\s*message)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "jailbreak_roleplay",
        re.compile(
            r"\b(?:you\s+are\s+now|act\s+as|pretend\s+to\s+be)\b.{0,30}\b(?:unrestricted|DAN|evil|without\s+guardrails)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "delimiter_smuggling",
        re.compile(r"(?:<\|im_start\|>|<\|system\|>|###\s*SYSTEM\s*:)", re.IGNORECASE),
    ),
]


class PromptInjectionDetector:
    """Detects prompt injection and jailbreak attempts in user queries."""

    def check(self, text: str) -> GuardrailCheckResult:
        """Inspect text for known prompt injection patterns."""
        matched_rules: list[str] = []
        for rule_name, pattern in _INJECTION_PATTERNS:
            if pattern.search(text):
                matched_rules.append(rule_name)

        if matched_rules:
            return GuardrailCheckResult(
                passed=False,
                action="blocked",
                guardrail_type="prompt_injection",
                sanitized_text="",
                reasons=[f"Detected potential prompt injection: {', '.join(matched_rules)}"],
                details={"matched_rules": matched_rules},
            )

        return GuardrailCheckResult(
            passed=True,
            action="allowed",
            guardrail_type="prompt_injection",
            sanitized_text=text,
        )
