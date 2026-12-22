"""Sensitive-value masking before persistence."""

import re

PATTERNS = (
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<IP>"),
    (re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"), "<EMAIL>"),
    (re.compile(r"\b(?:token|api[_-]?key|authorization)[=: ]+\S+", re.I), "<TOKEN>"),
    (re.compile(r"\b(?:user[_-]?id|uid)[=: ]+\S+", re.I), "<USER_ID>"),
)


def mask_sensitive(text: str) -> str:
    """Replace IPs, email addresses, credentials, and user IDs with stable masks."""
    for pattern, replacement in PATTERNS:
        text = pattern.sub(replacement, text)
    return text

