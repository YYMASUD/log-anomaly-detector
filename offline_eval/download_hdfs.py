"""Download Loghub HDFS data without bundling a large dataset."""

import argparse
from pathlib import Path
from urllib.request import Request, urlopen
import os


HDFS_URL = os.getenv("HDFS_LOG_URL", "https://raw.githubusercontent.com/logpai/loghub/master/HDFS/HDFS.log")
LABEL_URL = os.getenv("HDFS_LABEL_URL", "https://raw.githubusercontent.com/logpai/loghub/master/HDFS/anomaly_label.csv")


def download(output: Path) -> None:
    """Download the public HDFS log and anomaly-label files."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(Request(HDFS_URL, headers={"User-Agent": "log-anomaly-detector"}), timeout=60) as response:
        output.write_bytes(response.read())
    labels = output.with_name("anomaly_label.csv")
    with urlopen(Request(LABEL_URL, headers={"User-Agent": "log-anomaly-detector"}), timeout=60) as response:
        labels.write_bytes(response.read())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data/HDFS_README.md"))
    download(parser.parse_args().output)
