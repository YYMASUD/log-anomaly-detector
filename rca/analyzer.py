"""Rule-based root-cause analysis."""

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class RootCauseReport:
    """Explain an anomaly using masked event metadata."""

    first_template: str
    deployment_correlated: bool
    affected_services: tuple[str, ...]
    suggested_cause: str
    confidence: float


def analyze(events: list[dict[str, object]], deployments: list[datetime], at: datetime, window_minutes: int = 10) -> RootCauseReport:
    """Produce a deterministic report based on first error and deployment proximity."""
    first = events[0] if events else {}
    template = str(first.get("template", "unknown"))
    services = tuple(sorted({str(event.get("service", "unknown")) for event in events}))
    deployment_correlated = any(abs(at - deployment) <= timedelta(minutes=window_minutes) for deployment in deployments)
    message = template.lower()
    if "timeout" in message:
        cause = "Database connectivity or query latency is likely affecting the service."
    elif "pool" in message:
        cause = "The database connection pool is likely exhausted under load."
    elif deployment_correlated:
        cause = "The anomaly is temporally correlated with a recent deployment."
    else:
        cause = "The first anomalous template is the most likely starting point."
    return RootCauseReport(template, deployment_correlated, services, cause, 0.85 if deployment_correlated else 0.65)

