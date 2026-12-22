"""Alert grouping and cooldown."""

from datetime import datetime, timedelta, timezone


class AlertDeduplicator:
    """Suppress repeated alerts for the same template set during cooldown."""

    def __init__(self, cooldown_minutes: int = 5) -> None:
        self.cooldown = timedelta(minutes=cooldown_minutes)
        self.last_sent: dict[str, datetime] = {}

    def allow(self, templates: tuple[str, ...], now: datetime | None = None) -> bool:
        """Return whether an alert key can be delivered now."""
        now = now or datetime.now(timezone.utc)
        key = ",".join(sorted(templates))
        previous = self.last_sent.get(key)
        if previous and now - previous < self.cooldown:
            return False
        self.last_sent[key] = now
        return True

