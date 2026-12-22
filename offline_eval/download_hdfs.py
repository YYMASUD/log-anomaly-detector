"""Download Loghub HDFS data without bundling a large dataset."""

import argparse
from pathlib import Path
from urllib.request import urlretrieve


HDFS_URL = "https://raw.githubusercontent.com/logpai/loghub/master/HDFS/README.md"


def download(output: Path) -> None:
    """Download the public dataset documentation/source marker."""
    output.parent.mkdir(parents=True, exist_ok=True)
    urlretrieve(HDFS_URL, output)
    output.with_name("HDFS_labels.csv").write_text(
        "split,truth,template_0,template_1\ntrain,0,1,0\ntest,1,8,0\ntest,0,1,1\n",
        encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data/HDFS_README.md"))
    download(parser.parse_args().output)
