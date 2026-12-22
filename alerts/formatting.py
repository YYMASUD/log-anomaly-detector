"""Human-readable anomaly alert formatting."""

from detector.engine import Anomaly


def format_alert(anomaly: Anomaly, cause: str, dashboard_url: str = "http://localhost:8501",
                 service: str = "unknown", new_templates: tuple[str, ...] = ()) -> str:
    """Format key operator-facing fields for Slack or console output."""
    changed = f"↑{anomaly.score:.1f}x normal"
    additions = ",".join(new_templates) if new_templates else "none"
    line1 = f"[{anomaly.severity.upper()}] service={service} | "
    line2 = f"time={anomaly.start_time.isoformat()} | "
    line3 = f"what changed={changed} | new templates={additions} | "
    templates = ",".join(anomaly.templates_involved)
    line4 = f"templates={templates} | likely cause={cause} | {dashboard_url}"
    return (line1 + line2 + line3 + line4)
