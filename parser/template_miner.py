"""Deterministic lightweight template miner with optional Drain3 integration."""

import re
from dataclasses import dataclass

from parser.masking import mask_sensitive


@dataclass(frozen=True)
class ParsedEvent:
    """A masked event and its stable template identifier."""

    template_id: str
    template: str
    parameters: tuple[str, ...]
    raw: dict[str, object]


class TemplateMiner:
    """Extract templates by replacing variable values with placeholders."""

    def __init__(self) -> None:
        self._ids: dict[str, str] = {}

    def parse(self, event: dict[str, object]) -> ParsedEvent:
        """Mask and parse one structured log event."""
        message = mask_sensitive(str(event.get("message", "")))
        parameters = tuple(re.findall(r"\b\d+(?:\.\d+)?\b", message))
        template = re.sub(r"\b\d+(?:\.\d+)?\b", "<*>" , message)
        template_id = self._ids.setdefault(template, f"T{len(self._ids) + 1:04d}")
        masked = {key: mask_sensitive(str(value)) if isinstance(value, str) else value for key, value in event.items()}
        return ParsedEvent(template_id, template, parameters, masked)

