"""Pre-LLM PII redaction utilities."""

import re


_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("PHONE", re.compile(r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b")),
    ("BANK_ACCT", re.compile(r"\bACCT-\d{6,12}\b")),
]


def redact_pii(text: str) -> tuple[str, dict[str, int]]:
    counts: dict[str, int] = {}
    cleaned = text
    for label, pattern in _PATTERNS:
        cleaned, count = pattern.subn(f"[REDACTED_{label}]", cleaned)
        if count:
            counts[label] = count
    return cleaned, counts
