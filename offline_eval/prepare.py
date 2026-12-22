"""Prepare labeled truth/prediction rows for offline evaluation."""

import argparse
import csv
from pathlib import Path


def prepare(input_path: Path, output_path: Path) -> None:
    """Normalize a CSV containing `truth` and optional `predicted` columns."""
    with input_path.open(encoding="utf-8") as source, output_path.open("w", newline="", encoding="utf-8") as target:
        rows = csv.DictReader(source)
        writer = csv.DictWriter(target, fieldnames=["truth", "predicted"])
        writer.writeheader()
        for row in rows:
            writer.writerow({"truth": row.get("truth", "0"), "predicted": row.get("predicted", "0")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.input, args.output)

