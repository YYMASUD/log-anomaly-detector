"""CPU-friendly DeepLog-style next-event baseline.

This uses a smoothed transition model rather than a heavyweight neural checkpoint,
keeping the promised laptop-first startup and training time while preserving the
same next-event/top-k interface.
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


class SequenceModel:
    """Learn transition frequencies and reject unlikely next templates."""

    def __init__(self) -> None:
        self.transitions: dict[str, Counter[str]] = defaultdict(Counter)

    def fit(self, sequences: list[list[str]]) -> "SequenceModel":
        """Train from per-request template sequences."""
        for sequence in sequences:
            for previous, current in zip(sequence, sequence[1:]):
                self.transitions[previous][current] += 1
        return self

    def top_k(self, previous: str, k: int = 3) -> list[str]:
        """Return most likely next templates."""
        return [item for item, _ in self.transitions[previous].most_common(k)]

    def is_unexpected(self, previous: str, current: str, k: int = 3) -> bool:
        """Return whether the next event is outside the top-k prediction."""
        return current not in self.top_k(previous, k)

    def save(self, path: Path) -> None:
        """Save transition counts."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({key: dict(value) for key, value in self.transitions.items()}), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "SequenceModel":
        """Load transition counts from disk."""
        model = cls()
        values = json.loads(path.read_text(encoding="utf-8"))
        model.transitions = defaultdict(Counter, {key: Counter(value) for key, value in values.items()})
        return model


def train_cli(output: Path, input_path: Path | None = None) -> None:
    """Train from JSON request sequences, using normal-labelled sequences only."""
    if input_path:
        rows = json.loads(input_path.read_text(encoding="utf-8"))
        sequences = [row["sequence"] for row in rows if row.get("label", "normal") == "normal"]
    else:
        sequences = [["login", "catalog", "checkout"], ["login", "catalog"]]
    if not sequences:
        raise ValueError("at least one normal sequence is required")
    SequenceModel().fit(sequences).save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["train"])
    parser.add_argument("--output", type=Path, default=Path("models/sequence.json"))
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    train_cli(args.output, args.input)
