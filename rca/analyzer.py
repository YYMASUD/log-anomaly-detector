"""Root-cause reports combining rules, deployment correlation, and history."""

import json
from dataclasses import dataclass
from datetime import datetime, timedelta

from rca.similarity import similar_incidents


@dataclass(frozen=True)
class RootCauseReport:
    """Explain an anomaly using masked event metadata and incident history."""

    first_template: str
    deployment_correlated: bool
    affected_services: tuple[str, ...]
    dependency_order: tuple[str, ...]
    similar_incidents: tuple[tuple[str, float], ...]
    suggested_cause: str
    confidence: float
    llm_summary: str | None = None


def _dependency_order(services: set[str], graph: dict[str, list[str]]) -> tuple[str, ...]:
    """Return a stable dependency-first order for affected services."""
    result: list[str] = []
    visiting: set[str] = set()

    def visit(service: str) -> None:
        if service in result or service in visiting:
            return
        visiting.add(service)
        for dependency in graph.get(service, []):
            if dependency in services:
                visit(dependency)
        visiting.remove(service)
        result.append(service)

    for service in sorted(services):
        visit(service)
    return tuple(result)


def analyze(events: list[dict[str, object]], deployments: list[datetime], at: datetime,
            window_minutes: int = 10, past_incidents: list[str] | None = None,
            dependency_graph: dict[str, list[str]] | None = None,
            llm_summary: str | None = None) -> RootCauseReport:
    """Produce a full root-cause report from masked event metadata only."""
    ordered = sorted(events, key=lambda event: str(event.get("timestamp", "")))
    first = ordered[0] if ordered else {}
    template = str(first.get("template", "unknown"))
    services = {str(event.get("service", "unknown")) for event in events}
    correlated = any(abs(at - deployment) <= timedelta(minutes=window_minutes) for deployment in deployments)
    graph = dependency_graph or {"auth": [], "catalog": ["auth"], "payment": ["catalog"]}
    query = " ".join(f"{event.get('template', '')} {event.get('service', '')}" for event in ordered)
    similar = tuple(similar_incidents(query, past_incidents or [], 3))
    message = template.lower()
    if "timeout" in message:
        cause, confidence = "Database connectivity or query latency is likely affecting the service.", 0.88
    elif "pool" in message:
        cause, confidence = "The database connection pool is likely exhausted under load.", 0.9
    elif "memory" in message or "out of memory" in message:
        cause, confidence = "Memory growth suggests a leak or unbounded allocation in the affected service.", 0.84
    elif "authentication" in message:
        cause, confidence = "The authentication service is receiving an unusual failed-login burst.", 0.82
    elif correlated:
        cause, confidence = "The anomaly is temporally correlated with a recent deployment.", 0.85
    else:
        cause, confidence = "The first anomalous template is the most likely starting point.", 0.65
    if correlated:
        confidence = min(0.98, confidence + 0.05)
    return RootCauseReport(template, correlated, tuple(sorted(services)), _dependency_order(services, graph),
                           similar, cause, confidence, llm_summary)


def report_prompt(report: RootCauseReport, counts: dict[str, int]) -> str:
    """Create a masked, count-only prompt suitable for an optional local LLM."""
    return json.dumps({"first_template": report.first_template, "services": report.affected_services,
                       "dependency_order": report.dependency_order, "counts": counts,
                       "suggested_cause": report.suggested_cause}, sort_keys=True)
