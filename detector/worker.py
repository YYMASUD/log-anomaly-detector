"""Detection worker consuming parsed Redis events."""

import json
import os
import time
import json as json_module
import signal
from datetime import datetime, timezone

import redis

from detector.engine import DetectionEngine
from detector.aggregation import CountWindow, WindowAggregator
from alerts.dedup import AlertDeduplicator
from alerts.formatting import format_alert
from alerts.slack import send_alert
from config.settings import get_settings
from rca.analyzer import analyze, report_prompt
from rca.llm_summary import summarize
from storage.models import AnomalyRecord, make_session_factory


def run(redis_url: str, database_url: str) -> None:
    """Consume parsed events and persist detector results."""
    client = redis.Redis.from_url(redis_url, decode_responses=True)
    try:
        client.xgroup_create("logs:parsed", "detector", id="0", mkstream=True)
    except redis.ResponseError as error:
        if "BUSYGROUP" not in str(error):
            raise
    session_factory = make_session_factory(database_url)
    engine = DetectionEngine()
    settings = get_settings()
    dedup = AlertDeduplicator(settings.alert_cooldown_minutes)
    history: dict[str, list[float]] = {}
    aggregator = WindowAggregator(settings.detector_window_seconds)

    def persist_and_alert(anomaly) -> None:
        """Persist one anomaly and use console fallback when Slack is unset."""
        graph = json_module.loads(settings.dependency_graph)
        report = analyze([{"template": anomaly.templates_involved[0], "service": "unknown"}], [], anomaly.start_time,
                         settings.rca_deploy_window_minutes, dependency_graph=graph)
        if settings.llm_enabled:
            summary = summarize(report_prompt(report, {anomaly.templates_involved[0]: int(anomaly.score)}), True, settings.llm_endpoint)
            report = analyze([{"template": anomaly.templates_involved[0], "service": "unknown"}], [], anomaly.start_time,
                             settings.rca_deploy_window_minutes, dependency_graph=graph, llm_summary=summary)
        with session_factory.begin() as session:
            session.add(AnomalyRecord(id=anomaly.id, start_time=anomaly.start_time,
                                      detectors_triggered=list(anomaly.detectors_triggered),
                                      templates_involved=list(anomaly.templates_involved),
                                      severity=anomaly.severity, score=anomaly.score,
                                      root_cause=report.suggested_cause))
        levels = {"low": 0, "medium": 1, "high": 2, "critical": 3}
        if levels.get(anomaly.severity, 0) >= levels.get(settings.alert_minimum_severity, 1) and dedup.allow(anomaly.templates_involved):
            send_alert(format_alert(anomaly, report.suggested_cause, settings.dashboard_url,
                                    report.affected_services[0] if report.affected_services else "unknown",
                                    anomaly.templates_involved if "new_template" in anomaly.detectors_triggered else ()),
                        settings.slack_webhook_url)

    def process_window(window: CountWindow) -> None:
        """Evaluate each template count against its previous 30 windows."""
        for template_id, count in window.counts.items():
            values = history.setdefault(template_id, [])
            anomaly = engine.evaluate_window(template_id, window.levels[template_id], values[-30:], count, window.start_time)
            values.append(count)
            if anomaly:
                persist_and_alert(anomaly)

    running = True
    def shutdown(*_args: object) -> None:
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    while running:
        messages = client.xreadgroup("detector", "detector-1", {"logs:parsed": ">"}, count=50, block=1000)
        for _, entries in messages:
            for message_id, values in entries:
                event = json.loads(values["event"])
                template_id = str(event["template_id"])
                timestamp = datetime.fromisoformat(str(event["timestamp"]).replace("Z", "+00:00")) if event.get("timestamp") else None
                completed = aggregator.add(template_id, str(event.get("level", "INFO")), str(event.get("service", "unknown")), timestamp)
                if completed:
                    process_window(completed)
                anomaly = engine.evaluate(template_id, str(event.get("level", "INFO")), [], 1, timestamp)
                if anomaly:
                    persist_and_alert(anomaly)
                client.xack("logs:parsed", "detector", message_id)
        if aggregator.current and time.time() - aggregator.current.start_time.timestamp() >= settings.detector_window_seconds:
            process_window(aggregator.flush())


if __name__ == "__main__":
    run(os.getenv("REDIS_URL", "redis://localhost:6379/0"), os.getenv("DATABASE_URL", "sqlite:///logs.db"))
