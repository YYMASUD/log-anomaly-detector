"""Composable detection engine."""

from dataclasses import dataclass
from datetime import datetime, timezone

from detector.new_template import NewTemplateDetector
from detector.spike import is_spike


@dataclass(frozen=True)
class Anomaly:
    """Normalized anomaly record."""

    id: str
    start_time: datetime
    detectors_triggered: tuple[str, ...]
    templates_involved: tuple[str, ...]
    severity: str
    score: float


class DetectionEngine:
    """Combine new-template and count-spike signals."""

    def __init__(self, threshold: float = 4.0) -> None:
        self.threshold = threshold
        self.new_templates = NewTemplateDetector()

    def evaluate(self, template_id: str, level: str, history: list[float], current: int) -> Anomaly | None:
        """Evaluate one event/window and return a normalized anomaly when applicable."""
        signals: list[str] = []
        severity = "low"
        new = self.new_templates.check(template_id, level)
        if new:
            signals.append("new_template")
            severity = str(new["severity"])
        if is_spike(history, current, self.threshold):
            signals.append("spike")
            severity = "high" if severity == "low" else "critical"
        if not signals:
            return None
        score = max(1.0, current / max(1.0, sum(history) / max(1, len(history))))
        return Anomaly(str(id((template_id, current))), datetime.now(timezone.utc), tuple(signals), (template_id,), severity, score)

