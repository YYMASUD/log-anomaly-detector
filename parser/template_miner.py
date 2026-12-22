"""Deterministic lightweight template miner with optional Drain3 integration."""

import re
from dataclasses import dataclass
import json
from pathlib import Path

from parser.masking import mask_sensitive

try:
    from drain3.template_miner import TemplateMiner as DrainTemplateMiner
    from drain3.template_miner_config import TemplateMinerConfig
    from drain3.persistence_handler import FilePersistenceHandler
except ImportError:  # pragma: no cover
    DrainTemplateMiner = None
    TemplateMinerConfig = None
    FilePersistenceHandler = None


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
        fallback_state = state_path.with_suffix(".json") if state_path else None
        if fallback_state and fallback_state.exists():
            self._ids = json.loads(fallback_state.read_text(encoding="utf-8"))
        self._drain = None
        if DrainTemplateMiner is not None:
            config = TemplateMinerConfig()
            config.profiling_enabled = False
            persistence = FilePersistenceHandler(str(state_path)) if state_path and FilePersistenceHandler else None
            self._drain = DrainTemplateMiner(config=config, persistence_handler=persistence)

    def parse(self, event: dict[str, object]) -> ParsedEvent:
        """Mask and parse one structured log event."""
        message = mask_sensitive(str(event.get("message", "")))
        if self._drain is not None:
            result = self._drain.add_log_message(message)
            template = result.get("template_mined", message)
            template_id = str(result.get("cluster_id", len(self._ids) + 1))
            parameters = tuple(str(item) for item in result.get("parameter_list", ()))
            self._ids.setdefault(template, template_id)
        else:
            parameters = tuple(re.findall(r"\b\d+(?:\.\d+)?\b", message))
            template = re.sub(r"\b\d+(?:\.\d+)?\b", "<*>", message)
            template_id = self._ids.setdefault(template, f"T{len(self._ids) + 1:04d}")
        if self.state_path and self._drain is None:
            fallback_state = self.state_path.with_suffix(".json")
            fallback_state.parent.mkdir(parents=True, exist_ok=True)
            fallback_state.write_text(json.dumps(self._ids, sort_keys=True), encoding="utf-8")
        masked = {key: mask_sensitive(str(value)) if isinstance(value, str) else value for key, value in event.items()}
        return ParsedEvent(template_id, template, parameters, masked)
