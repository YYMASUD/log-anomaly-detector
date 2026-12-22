"""Evaluate demo chaos detection against start/end ground truth events."""

import argparse
import json
from datetime import datetime
from pathlib import Path


def _time(value: str) -> datetime:
    """Parse an ISO timestamp."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def evaluate(ground_truth: Path, anomalies: Path, output: Path | None = None) -> dict[str, float]:
    """Calculate detection rate, mean time-to-detect, false alerts/hour, and RCA accuracy."""
    truth = [json.loads(line) for line in ground_truth.read_text(encoding="utf-8").splitlines() if line]
    detected = [json.loads(line) for line in anomalies.read_text(encoding="utf-8").splitlines() if line]
    starts = {item["scenario"]: _time(item["time"]) for item in truth if item.get("enabled")}
    ends = {item["scenario"]: _time(item["time"]) for item in truth if not item.get("enabled")}
    delays: list[float] = []
    matched = 0
    accurate = 0
    for scenario, started in starts.items():
        candidates = [item for item in detected if item.get("scenario") == scenario]
        if candidates:
            matched += 1
            detected_at = _time(candidates[0]["time"])
            delays.append(max(0.0, (detected_at - started).total_seconds()))
            accurate += int(bool(candidates[0].get("root_cause_correct", False)))
    if starts and ends:
        duration_hours = max((max(ends.values()) - min(starts.values())).total_seconds() / 3600, 1 / 3600)
    else:
        duration_hours = 1 / 3600
    metrics = {"detection_rate": matched / len(starts) if starts else 0.0,
               "mean_time_to_detect_seconds": sum(delays) / len(delays) if delays else 0.0,
               "false_alerts_per_hour": len([item for item in detected if item.get("scenario") not in starts]) / duration_hours,
               "root_cause_accuracy": accurate / matched if matched else 0.0}
    if output:
        output.write_text("# Demo App Evaluation\n\n| Metric | Value |\n|---|---:|\n" +
                          "\n".join(f"| {key} | {value:.3f} |" for key, value in metrics.items()) + "\n", encoding="utf-8")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ground_truth", type=Path)
    parser.add_argument("anomalies", type=Path)
    parser.add_argument("--output", type=Path, default=Path("offline_eval/demo_results.md"))
    args = parser.parse_args()
    evaluate(args.ground_truth, args.anomalies, args.output)
