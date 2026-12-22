"""Prepare labeled truth/prediction rows for offline evaluation."""

import argparse
import csv
from pathlib import Path


def prepare(input_path: Path, output_path: Path) -> None:
    """Normalize a CSV containing `truth` and optional `predicted` columns."""
    with input_path.open(encoding="utf-8") as source, output_path.open("w", newline="", encoding="utf-8") as target:
        rows = csv.DictReader(source)
        source_fields = rows.fieldnames or []
        feature_fields = [field for field in source_fields if field not in {"truth", "split", "predicted"}]
        writer = csv.DictWriter(target, fieldnames=["split", "truth", *feature_fields])
        writer.writeheader()
        for index, row in enumerate(rows):
            writer.writerow({"split": row.get("split", "train" if index < 70 else "test"),
                             "truth": row.get("truth", "0"),
                             **{field: row.get(field, "0") for field in feature_fields}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.input, args.output)
