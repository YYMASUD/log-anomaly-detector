"""Prepare labeled truth/prediction rows for offline evaluation."""

import argparse
import csv
import re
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


def prepare_hdfs(log_path: Path, labels_path: Path, output_path: Path) -> None:
    """Build labeled block-count rows from the HDFS log and labels."""
    labels = {row["BlockId"]: int(row["Label"] == "Anomaly")
              for row in csv.DictReader(labels_path.open(encoding="utf-8"))}
    blocks: dict[str, int] = {}
    for line in log_path.open(encoding="utf-8", errors="replace"):
        match = re.search(r"(blk_-?\d+)", line)
        if match:
            blocks[match.group(1)] = blocks.get(match.group(1), 0) + 1
    with output_path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=["split", "truth", "count"])
        writer.writeheader()
        for index, (block, count) in enumerate(blocks.items()):
            writer.writerow({"split": "train" if index % 5 else "test", "truth": labels.get(block, 0), "count": count})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--hdfs-log", type=Path)
    parser.add_argument("--hdfs-labels", type=Path)
    args = parser.parse_args()
    if args.hdfs_log and args.hdfs_labels:
        prepare_hdfs(args.hdfs_log, args.hdfs_labels, args.output)
    else:
        prepare(args.input, args.output)
