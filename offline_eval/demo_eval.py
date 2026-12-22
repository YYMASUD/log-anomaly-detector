"""Evaluate detector events against chaos ground truth."""

import json
from pathlib import Path


def evaluate(ground_truth: Path, anomalies: Path) -> dict[str, float]:
    """Return detection rate and alert count metrics from JSONL files."""
    truth = [json.loads(line) for line in ground_truth.read_text(encoding="utf-8").splitlines() if line]
    detected = [json.loads(line) for line in anomalies.read_text(encoding="utf-8").splitlines() if line]
    starts = {item["scenario"] for item in truth if item.get("enabled")}
    matched = sum(1 for scenario in starts if any(item.get("scenario") == scenario for item in detected))
    return {"detection_rate": matched / len(starts) if starts else 0.0, "alerts": float(len(detected))}

