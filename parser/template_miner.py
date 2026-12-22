"""Deterministic lightweight template miner with optional Drain3 integration."""

import re
from dataclasses import dataclass
import json
from pathlib import Path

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

    def __init__(self, state_path: Path | None = None) -> None:
        self._ids: dict[str, str] = {}
        self.state_path = state_path
        if state_path and state_path.exists():
            self._ids = json.loads(state_path.read_text(encoding="utf-8"))

    def parse(self, event: dict[str, object]) -> ParsedEvent:
        """Mask and parse one structured log event."""
        message = mask_sensitive(str(event.get("message", "")))
        parameters = tuple(re.findall(r"\b\d+(?:\.\d+)?\b", message))
        template = re.sub(r"\b\d+(?:\.\d+)?\b", "<*>" , message)
        template_id = self._ids.setdefault(template, f"T{len(self._ids) + 1:04d}")
        if self.state_path:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            self.state_path.write_text(json.dumps(self._ids, sort_keys=True), encoding="utf-8")
        masked = {key: mask_sensitive(str(value)) if isinstance(value, str) else value for key, value in event.items()}
        return ParsedEvent(template_id, template, parameters, masked)
