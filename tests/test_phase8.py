"""Phase 8 evaluation and detector coverage tests."""

from pathlib import Path

from detector.aggregation import WindowAggregator
from offline_eval.demo_eval import evaluate
from rca.analyzer import analyze


def test_window_rollover() -> None:
    aggregator = WindowAggregator(60)
    assert aggregator.add("T1", "ERROR", "payment") is None
    completed = aggregator.add("T1", "ERROR", "payment")
    assert completed is None


def test_rca_dependency_order_and_similarity() -> None:
    report = analyze([{"template": "pool exhausted", "service": "payment"}], [],
                     __import__("datetime").datetime.now(__import__("datetime").datetime.UTC),
                     past_incidents=["payment pool exhausted"])
    assert report.dependency_order == ("payment",)
    assert report.similar_incidents


def test_demo_metrics(tmp_path: Path) -> None:
    ground_truth = tmp_path / "truth.jsonl"
    anomalies = tmp_path / "anomalies.jsonl"
    ground_truth.write_text('{"scenario":"db_timeout","enabled":true,"time":"2026-01-01T00:00:00+00:00"}\n'
                            '{"scenario":"db_timeout","enabled":false,"time":"2026-01-01T00:01:00+00:00"}\n')
    anomalies.write_text('{"scenario":"db_timeout","time":"2026-01-01T00:00:05+00:00","root_cause_correct":true}\n')
    assert evaluate(ground_truth, anomalies)["detection_rate"] == 1.0
