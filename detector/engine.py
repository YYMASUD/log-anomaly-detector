"""Composable detection engine."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib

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

    def __init__(self, threshold: float = 4.0, minimum_count: int = 3) -> None:
        self.threshold = threshold
        self.minimum_count = minimum_count
        self.new_templates = NewTemplateDetector()

    def evaluate(self, template_id: str, level: str, history: list[float], current: int,
                 start_time: datetime | None = None) -> Anomaly | None:
        """Evaluate one event/window and return a normalized anomaly when applicable."""
        return self._evaluate(template_id, level, history, current, start_time, check_new=True)

    def evaluate_window(self, template_id: str, level: str, history: list[float], current: int,
                        start_time: datetime | None = None) -> Anomaly | None:
        """Evaluate a completed count window without re-triggering first-seen detection."""
        return self._evaluate(template_id, level, history, current, start_time, check_new=False)

    def _evaluate(self, template_id: str, level: str, history: list[float], current: int,
                  start_time: datetime | None, check_new: bool) -> Anomaly | None:
        signals: list[str] = []
        severity = "low"
        new = self.new_templates.check(template_id, level) if check_new else None
        if new:
            signals.append("new_template")
            severity = str(new["severity"])
        if is_spike(history, current, self.threshold, self.minimum_count):
            signals.append("spike")
            severity = "high" if severity == "low" else "critical"
        if not signals:
            return None
        score = max(1.0, current / max(1.0, sum(history) / max(1, len(history))))
        fingerprint = f"{template_id}:{','.join(signals)}:{current}"
        anomaly_id = hashlib.sha256(fingerprint.encode()).hexdigest()[:16]
        return Anomaly(anomaly_id, start_time or datetime.now(timezone.utc), tuple(signals), (template_id,), severity, score)
