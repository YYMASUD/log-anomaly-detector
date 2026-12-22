"""Fixed one-minute template-count windows for the detection engine."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class CountWindow:
    """Counts and representative metadata for one UTC window."""

    start_time: datetime
    counts: Counter[str]
    levels: dict[str, str]
    services: dict[str, set[str]]


class WindowAggregator:
    """Aggregate parsed events into fixed-length windows."""

    def __init__(self, window_seconds: int = 60) -> None:
        self.window_seconds = window_seconds
        self.current: CountWindow | None = None

    def add(self, template_id: str, level: str, service: str, timestamp: datetime | None = None) -> CountWindow | None:
        """Add an event and return a completed prior window when it rolls over."""
        timestamp = timestamp or datetime.now(timezone.utc)
        epoch = int(timestamp.timestamp())
        start = datetime.fromtimestamp(epoch - epoch % self.window_seconds, tz=timezone.utc)
        if self.current is None:
            self.current = CountWindow(start, Counter(), {}, {})
        completed = None
        if start > self.current.start_time:
            completed = self.current
            self.current = CountWindow(start, Counter(), {}, {})
        assert self.current is not None
        self.current.counts[template_id] += 1
        self.current.levels[template_id] = level
        self.current.services.setdefault(template_id, set()).add(service)
        return completed

    def flush(self) -> CountWindow | None:
        """Return and clear the current partial window."""
        completed, self.current = self.current, None
        return completed

