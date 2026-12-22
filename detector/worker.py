"""Detection worker consuming parsed Redis events."""

import json
import os
import time
import json as json_module
import signal
from pathlib import Path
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
from storage.models import AnomalyRecord, GroundTruthEvent, make_session_factory
from detector.isolation_forest import WindowIsolationForest
from detector.lstm_model import SequenceModel


def run(redis_url: str, database_url: str) -> None:
    """Consume parsed events and persist detector results."""
    client = redis.Redis.from_url(redis_url, decode_responses=True)
    try:
        client.xgroup_create("logs:parsed", "detector", id="0", mkstream=True)
    except redis.ResponseError as error:
        if "BUSYGROUP" not in str(error):
            raise
    session_factory = make_session_factory(database_url)
    settings = get_settings()
    engine = DetectionEngine(settings.anomaly_spike_z_threshold, settings.anomaly_minimum_count)
    dedup = AlertDeduplicator(settings.alert_cooldown_minutes)
    aggregator = WindowAggregator(settings.detector_window_seconds)
    state_path = Path(settings.detector_state_file)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    history: dict[str, list[float]] = state.get("history", {})
    event_context: dict[str, dict[str, object]] = {}
    forest = WindowIsolationForest.load(Path(settings.isolation_forest_file)) if Path(settings.isolation_forest_file).exists() else None
    sequence_model = SequenceModel.load(Path(settings.sequence_model_file)) if Path(settings.sequence_model_file).exists() else None
    sequences: dict[str, list[str]] = {}

    def persist_and_alert(anomaly) -> None:
        """Persist one anomaly and use console fallback when Slack is unset."""
        graph = json_module.loads(settings.dependency_graph)
        context = event_context.get(anomaly.templates_involved[0], {"template": anomaly.templates_involved[0], "service": "unknown"})
        with session_factory() as lookup:
            deployments = [item.event_time for item in lookup.query(GroundTruthEvent).filter(GroundTruthEvent.scenario == "bad_deploy", GroundTruthEvent.action == "on").all()]
            incidents = [item.root_cause or "" for item in lookup.query(AnomalyRecord).limit(100).all()]
        report = analyze([context], deployments, anomaly.start_time, settings.rca_deploy_window_minutes,
                         incidents, graph)
        if settings.llm_enabled:
            summary = summarize(report_prompt(report, {anomaly.templates_involved[0]: int(anomaly.score)}), True, settings.llm_endpoint)
            report = analyze([context], deployments, anomaly.start_time, settings.rca_deploy_window_minutes,
                             incidents, graph, summary)
        with session_factory.begin() as session:
            session.add(AnomalyRecord(id=anomaly.id, start_time=anomaly.start_time,
                                      detectors_triggered=list(anomaly.detectors_triggered),
                                      templates_involved=list(anomaly.templates_involved),
                                      severity=anomaly.severity, score=anomaly.score,
                                      root_cause=report.suggested_cause, rca_confidence=report.confidence,
                                      dependency_order=list(report.dependency_order),
                                      similar_incidents=[{"text": text, "score": score} for text, score in report.similar_incidents],
                                      deployment_correlated=report.deployment_correlated,
                                      llm_summary=report.llm_summary,
                                      affected_services=list(report.affected_services)))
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
            if forest and forest.feature_count == 1 and forest.predict([float(count)]):
                anomaly = anomaly or engine.evaluate_window(template_id, window.levels[template_id], values[-30:], count, window.start_time)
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
                event_context[template_id] = event
                timestamp = datetime.fromisoformat(str(event["timestamp"]).replace("Z", "+00:00")) if event.get("timestamp") else None
                request_id = str(event.get("request_id") or "")
                if request_id:
                    previous = sequences.setdefault(request_id, [])
                    if sequence_model and previous and sequence_model.is_unexpected(previous, template_id):
                        anomaly = engine.evaluate(template_id, str(event.get("level", "INFO")), [], 1, timestamp)
                        if anomaly:
                            anomaly = anomaly.__class__(anomaly.id, anomaly.start_time,
                                tuple((*anomaly.detectors_triggered, "sequence")), anomaly.templates_involved,
                                "high", anomaly.score)
                            persist_and_alert(anomaly)
                    previous.append(template_id)
                completed = aggregator.add(template_id, str(event.get("level", "INFO")), str(event.get("service", "unknown")), timestamp)
                if completed:
                    process_window(completed)
                anomaly = engine.evaluate(template_id, str(event.get("level", "INFO")), [], 1, timestamp)
                if anomaly:
                    persist_and_alert(anomaly)
                client.xack("logs:parsed", "detector", message_id)
                state_path.write_text(json.dumps({"history": history}), encoding="utf-8")
        if aggregator.current and time.time() - aggregator.current.start_time.timestamp() >= settings.detector_window_seconds:
            process_window(aggregator.flush())
    if aggregator.current:
        process_window(aggregator.flush())
    client.close()


if __name__ == "__main__":
    run(os.getenv("REDIS_URL", "redis://localhost:6379/0"), os.getenv("DATABASE_URL", "sqlite:///logs.db"))
