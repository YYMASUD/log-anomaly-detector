from datetime import datetime, timedelta, timezone

from alerts.dedup import AlertDeduplicator
from detector.spike import is_spike
from parser.masking import mask_sensitive
from parser.template_miner import TemplateMiner
from rca.analyzer import analyze


def test_masking_removes_sensitive_values() -> None:
    masked = mask_sensitive("email a@example.com from 10.0.0.1 token=secret uid=42")
    assert "a@example.com" not in masked
    assert "10.0.0.1" not in masked
    assert "secret" not in masked
    assert "42" not in masked


def test_template_miner_is_stable() -> None:
    miner = TemplateMiner()
    first = miner.parse({"message": "checkout user-id=12", "service": "payment"})
    second = miner.parse({"message": "checkout user-id=99", "service": "payment"})
    assert first.template_id == second.template_id
    assert "99" not in second.template


def test_spike_requires_minimum_count() -> None:
    assert is_spike([1, 2, 1, 2], 10, threshold=2, minimum=3)
    assert not is_spike([1, 2, 1, 2], 2, threshold=2, minimum=3)


def test_dedup_cooldown() -> None:
    dedup = AlertDeduplicator(5)
    now = datetime.now(timezone.utc)
    assert dedup.allow(("T1",), now)
    assert not dedup.allow(("T1",), now + timedelta(minutes=1))
    assert dedup.allow(("T1",), now + timedelta(minutes=6))


def test_rca_deployment_correlation() -> None:
    now = datetime.now(timezone.utc)
    report = analyze([{"template": "database timeout", "service": "payment"}], [now], now)
    assert report.deployment_correlated
    assert "Database" in report.suggested_cause
