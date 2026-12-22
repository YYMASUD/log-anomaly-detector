"""Detection worker consuming parsed Redis events."""

import json
import os

import redis

from detector.engine import DetectionEngine
from alerts.dedup import AlertDeduplicator
from alerts.formatting import format_alert
from alerts.slack import send_alert
from config.settings import get_settings
from rca.analyzer import analyze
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
    dedup = AlertDeduplicator()
    history: dict[str, list[float]] = {}
    while True:
        messages = client.xreadgroup("detector", "detector-1", {"logs:parsed": ">"}, count=50, block=1000)
        for _, entries in messages:
            for message_id, values in entries:
                event = json.loads(values["event"])
                template_id = str(event["template_id"])
                counts = history.setdefault(template_id, [])
                anomaly = engine.evaluate(template_id, str(event.get("level", "INFO")), counts[-30:], 1)
                counts.append(1)
                if anomaly:
                    report = analyze([event], [], anomaly.start_time)
                    with session_factory.begin() as session:
                        session.add(AnomalyRecord(id=anomaly.id, start_time=anomaly.start_time,
                                                 detectors_triggered=list(anomaly.detectors_triggered),
                                                 templates_involved=list(anomaly.templates_involved),
                                                 severity=anomaly.severity, score=anomaly.score,
                                                 root_cause=report.suggested_cause))
                    if dedup.allow(anomaly.templates_involved):
                        send_alert(format_alert(anomaly, report.suggested_cause), settings.slack_webhook_url)
                client.xack("logs:parsed", "detector", message_id)


if __name__ == "__main__":
    run(os.getenv("REDIS_URL", "redis://localhost:6379/0"), os.getenv("DATABASE_URL", "sqlite:///logs.db"))
