"""Human-readable anomaly alert formatting."""

from detector.engine import Anomaly


def format_alert(anomaly: Anomaly, cause: str, dashboard_url: str = "http://localhost:8501",
                 service: str = "unknown", new_templates: tuple[str, ...] = ()) -> str:
    """Format key operator-facing fields for Slack or console output."""
    changed = f"↑{anomaly.score:.1f}x normal"
    additions = ",".join(new_templates) if new_templates else "none"
    return (f"[{anomaly.severity.upper()}] service={service} time={anomaly.start_time.isoformat()} | "
            f"what changed={changed} | new templates={additions} | "
            f"templates={','.join(anomaly.templates_involved)} | likely cause={cause} | {dashboard_url}")
