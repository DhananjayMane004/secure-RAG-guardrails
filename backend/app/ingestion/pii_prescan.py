"""Lightweight regex-based PII pre-scanner and redactor for document ingestion."""

import re

_PII_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "EMAIL",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "[REDACTED_EMAIL]",
    ),
    (
        "SSN",
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "[REDACTED_SSN]",
    ),
    (
        "PHONE",
        re.compile(r"(?<!\w)(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b"),
        "[REDACTED_PHONE]",
    ),
    (
        "CREDIT_CARD",
        re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
        "[REDACTED_CARD]",
    ),
    (
        "API_KEY",
        re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
        "[REDACTED_SECRET]",
    ),
]


def scan_and_redact_pii(text: str) -> tuple[str, list[str]]:
    """Redact common PII/secret patterns and return (cleaned_text, detected_types)."""
    cleaned = text
    findings: list[str] = []
    for label, pattern, replacement in _PII_PATTERNS:
        if pattern.search(cleaned):
            findings.append(label)
            cleaned = pattern.sub(replacement, cleaned)
    return cleaned, findings
