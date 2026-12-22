"""End-to-end in-process test for chaos -> structured log -> anomaly."""

from detector.engine import DetectionEngine
from demo_app.chaos import set_scenario
from parser.template_miner import TemplateMiner


def test_failure_injection_creates_anomaly() -> None:
    set_scenario("db_timeout", True)
    event = {"level": "ERROR", "service": "payment", "message": "database connection timeout"}
    parsed = TemplateMiner().parse(event)
    anomaly = DetectionEngine().evaluate(parsed.template_id, event["level"], [0, 0, 1, 0], 8)
    set_scenario("db_timeout", False)
    assert anomaly is not None
    assert "new_template" in anomaly.detectors_triggered
