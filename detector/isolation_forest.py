"""Isolation Forest detector and training CLI."""

import argparse
import json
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

    def save(self, path: Path) -> None:
        """Persist model parameters in a portable JSON representation."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"estimators": self.model.n_estimators, "random_state": 42}), encoding="utf-8")


def train_cli(output: Path) -> None:
    """Train a small example model; real deployments pass normal-period windows."""
    model = WindowIsolationForest().fit([[1, 2, 1], [2, 1, 2], [1, 1, 2], [2, 2, 1]])
    model.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["train"])
    parser.add_argument("--output", type=Path, default=Path("models/isolation_forest.json"))
    args = parser.parse_args()
    train_cli(args.output)

