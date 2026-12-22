"""Isolation Forest detector and training CLI."""

import argparse
import json
import pickle
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest


class WindowIsolationForest:
    """Detect unusual template-count vectors."""

    def __init__(self, model: IsolationForest | None = None) -> None:
        self.model = model or IsolationForest(n_estimators=100, contamination="auto", random_state=42)

    def fit(self, windows: list[list[float]]) -> "WindowIsolationForest":
        """Train on normal windows."""
        self.model.fit(np.asarray(windows, dtype=float))
        return self

    def predict(self, window: list[float]) -> bool:
        """Return true when the window is anomalous."""
        return bool(self.model.predict(np.asarray([window], dtype=float))[0] == -1)

    @property
    def feature_count(self) -> int:
        """Return the feature width expected by the fitted estimator."""
        return int(getattr(self.model, "n_features_in_", 0))

    def save(self, path: Path) -> None:
        """Persist the fitted estimator and feature width."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as output:
            pickle.dump(self.model, output)

    @classmethod
    def load(cls, path: Path) -> "WindowIsolationForest":
        """Load a fitted estimator."""
        with path.open("rb") as source:
            return cls(pickle.load(source))


def train_cli(output: Path, input_path: Path | None = None) -> None:
    """Train only on normal windows from JSON, or a small documented baseline."""
    if input_path:
        rows = json.loads(input_path.read_text(encoding="utf-8"))
        windows = [row["counts"] for row in rows if row.get("label", "normal") == "normal"]
    else:
        windows = [[1, 2, 1], [2, 1, 2], [1, 1, 2], [2, 2, 1]]
    if len(windows) < 2:
        raise ValueError("at least two normal windows are required")
    model = WindowIsolationForest().fit(windows)
    model.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["train"])
    parser.add_argument("--output", type=Path, default=Path("models/isolation_forest.json"))
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    train_cli(args.output, args.input)
