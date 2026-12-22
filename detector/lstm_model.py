"""Small CPU DeepLog-style PyTorch next-event model."""

import argparse
import json
from pathlib import Path

import torch
from torch import nn


class DeepLogLSTM(nn.Module):
    """Predict the next template ID from a short template sequence."""

    def __init__(self, vocabulary_size: int, embedding_size: int = 32, hidden_size: int = 64) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocabulary_size, embedding_size)
        self.lstm = nn.LSTM(embedding_size, hidden_size, batch_first=True)
        self.output = nn.Linear(hidden_size, vocabulary_size)

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        """Return next-template logits."""
        output, _ = self.lstm(self.embedding(values))
        return self.output(output[:, -1, :])


class SequenceModel:
    """Train and query a compact DeepLog-style LSTM model."""

    def __init__(self, model: DeepLogLSTM | None = None, vocabulary: dict[str, int] | None = None) -> None:
        self.vocabulary = vocabulary or {"<UNK>": 0}
        self.model = model

    def fit(self, sequences: list[list[str]], epochs: int = 3) -> "SequenceModel":
        """Train on per-request normal sequences."""
        for sequence in sequences:
            for item in sequence:
                if item not in self.vocabulary:
                    self.vocabulary[item] = len(self.vocabulary)
        self.model = DeepLogLSTM(len(self.vocabulary))
        examples = [(sequence[:index], sequence[index]) for sequence in sequences for index in range(1, len(sequence))]
        if not examples:
            return self
        optimizer = torch.optim.Adam(self.model.parameters(), lr=0.01)
        loss_function = nn.CrossEntropyLoss()
        self.model.train()
        for _ in range(epochs):
            for prefix, target in examples:
                values = torch.tensor([[self.vocabulary.get(item, 0) for item in prefix]], dtype=torch.long)
                target_value = torch.tensor([self.vocabulary[target]], dtype=torch.long)
                optimizer.zero_grad()
                loss_function(self.model(values), target_value).backward()
                optimizer.step()
        return self

    def top_k(self, sequence: list[str], k: int = 3) -> list[str]:
        """Return top-k next-template predictions."""
        if self.model is None or not sequence:
            return []
        self.model.eval()
        values = torch.tensor([[self.vocabulary.get(item, 0) for item in sequence]], dtype=torch.long)
        with torch.no_grad():
            indices = self.model(values).topk(min(k, len(self.vocabulary)), dim=1).indices[0].tolist()
        reverse = {value: key for key, value in self.vocabulary.items()}
        return [reverse[index] for index in indices]

    def is_unexpected(self, sequence: list[str], current: str, k: int = 3) -> bool:
        """Return whether an actual next event is outside the top-k predictions."""
        return current not in self.top_k(sequence, k)

    def save(self, path: Path) -> None:
        """Save model weights and vocabulary."""
        if self.model is None:
            raise ValueError("model has not been trained")
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"vocabulary": self.vocabulary, "state_dict": self.model.state_dict()}, path)

    @classmethod
    def load(cls, path: Path) -> "SequenceModel":
        """Load a trained model."""
        payload = torch.load(path, map_location="cpu", weights_only=False)
        model = DeepLogLSTM(len(payload["vocabulary"]))
        model.load_state_dict(payload["state_dict"])
        return cls(model, payload["vocabulary"])


def train_cli(output: Path, input_path: Path | None = None) -> None:
    """Train the LSTM from normal-labelled JSON sequences."""
    rows = json.loads(input_path.read_text(encoding="utf-8")) if input_path else []
    sequences = [row["sequence"] for row in rows if row.get("label", "normal") == "normal"]
    if not sequences:
        sequences = [["login", "catalog", "checkout"], ["login", "catalog"]]
    SequenceModel().fit(sequences).save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["train"])
    parser.add_argument("--output", type=Path, default=Path("models/deeplog_lstm.pt"))
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    train_cli(args.output, args.input)
