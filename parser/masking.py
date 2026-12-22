"""Sensitive-value masking before persistence."""

import re
import json
import os

PATTERNS = (
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<IP>"),
    (re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"), "<EMAIL>"),
    (re.compile(r"\b(?:token|api[_-]?key|authorization)[=: ]+\S+", re.I), "<TOKEN>"),
    (re.compile(r"\b(?:user[_-]?id|uid)[=: ]+\S+", re.I), "<USER_ID>"),
)


def mask_sensitive(text: str) -> str:
    """Replace sensitive values using built-in and configured regex masks."""
    configured = os.getenv("LOG_MASK_PATTERNS", "")
    extra: tuple[tuple[re.Pattern[str], str], ...] = ()
    if configured:
        try:
            values = json.loads(configured)
            extra = tuple((re.compile(item["pattern"]), item["replacement"]) for item in values)
        except (TypeError, ValueError, KeyError, json.JSONDecodeError):
            extra = ()
    for pattern, replacement in PATTERNS + extra:
        text = pattern.sub(replacement, text)
    return text
