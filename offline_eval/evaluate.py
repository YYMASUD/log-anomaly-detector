"""Offline evaluation entry point; metrics are computed from supplied CSV data."""

import argparse
import csv
from pathlib import Path


def evaluate(input_path: Path, output_path: Path) -> None:
    """Write precision, recall, and F1 for a prediction CSV with truth/predicted columns."""
    rows = list(csv.DictReader(input_path.open(encoding="utf-8")))
    truth = [row["truth"] == "1" for row in rows]
    predicted = [row["predicted"] == "1" for row in rows]
    tp = sum(a and b for a, b in zip(truth, predicted))
    fp = sum(not a and b for a, b in zip(truth, predicted))
    fn = sum(a and not b for a, b in zip(truth, predicted))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    output_path.write_text(f"# Evaluation Results\n\n| Method | Precision | Recall | F1 |\n|---|---:|---:|---:|\n| supplied predictions | {precision:.3f} | {recall:.3f} | {f1:.3f} |\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("offline_eval/results.md"))
    args = parser.parse_args()
    evaluate(args.input, args.output)

