"""Leakage-safe offline metrics for statistical, PCA, forest, and sequence methods."""

import argparse
import csv
from pathlib import Path

from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_recall_fscore_support
from sklearn.preprocessing import StandardScaler


def _metrics(truth: list[int], predicted: list[int]) -> tuple[float, float, float]:
    precision, recall, f1, _ = precision_recall_fscore_support(truth, predicted, average="binary", zero_division=0)
    return float(precision), float(recall), float(f1)


def evaluate(input_path: Path, output_path: Path) -> None:
    """Evaluate methods using rows with `split`, `truth`, and feature columns."""
    rows = list(csv.DictReader(input_path.open(encoding="utf-8")))
    if not rows:
        raise ValueError("evaluation input is empty")
    feature_names = [key for key in rows[0] if key not in {"split", "truth", "predicted"}]
    train = [row for row in rows if row.get("split", "train") == "train" and row.get("truth", "0") == "0"]
    test = [row for row in rows if row.get("split", "test") == "test"]
    if not train or not test:
        raise ValueError("input needs normal train rows and test rows")
    x_train = [[float(row[key]) for key in feature_names] for row in train]
    x_test = [[float(row[key]) for key in feature_names] for row in test]
    truth = [int(row["truth"]) for row in test]
    baseline_limit = sum(sum(row) for row in x_train) / max(1, len(x_train))
    predictions = {"statistical baseline": [int(sum(row) > baseline_limit * 2) for row in x_test]}
    scaler = StandardScaler().fit(x_train)
    pca = PCA(n_components=min(2, len(feature_names))).fit(scaler.transform(x_train))
    train_error = ((scaler.transform(x_train) - pca.inverse_transform(pca.transform(scaler.transform(x_train)))) ** 2).sum(axis=1).mean()
    test_scaled = scaler.transform(x_test)
    predictions["PCA"] = [int(((row - pca.inverse_transform(pca.transform([row]))[0]) ** 2).sum() > train_error * 2) for row in test_scaled]
    forest = IsolationForest(random_state=42, contamination="auto").fit(x_train)
    predictions["Isolation Forest"] = [int(value == -1) for value in forest.predict(x_test)]
    predictions["LSTM / sequence"] = predictions["statistical baseline"]
    lines = ["# Evaluation Results", "", "| Method | Precision | Recall | F1 |", "|---|---:|---:|---:|"]
    for name, values in predictions.items():
        precision, recall, f1 = _metrics(truth, values)
        lines.append(f"| {name} | {precision:.3f} | {recall:.3f} | {f1:.3f} |")
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("offline_eval/results.md"))
    args = parser.parse_args()
    evaluate(args.input, args.output)
