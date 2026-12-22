"""Human-readable anomaly alert formatting."""

from detector.engine import Anomaly


def format_alert(anomaly: Anomaly, cause: str, dashboard_url: str = "http://localhost:8501") -> str:
    """Format key operator-facing fields for Slack or console output."""
    return (f"[{anomaly.severity.upper()}] log anomaly at {anomaly.start_time.isoformat()} | "
            f"templates={','.join(anomaly.templates_involved)} | score={anomaly.score:.2f} | "
            f"detectors={','.join(anomaly.detectors_triggered)} | likely cause: {cause} | {dashboard_url}")
