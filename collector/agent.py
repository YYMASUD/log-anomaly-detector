"""Resilient JSONL-to-Redis Streams collector."""

import json
import os
import time
import signal
from collections.abc import Callable
from pathlib import Path

import redis


def collect(path: str, redis_url: str, stream: str = "logs:raw", stop: Callable[[], bool] | None = None) -> None:
    """Tail a log file, reconnecting after rotation or Redis outages."""
    client = redis.Redis.from_url(redis_url, decode_responses=True)
    position = 0
    inode = None
    running = True
    def shutdown(*_args: object) -> None:
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    while running and (stop is None or not stop()):
        file_path = Path(path)
        try:
            stat = file_path.stat()
            if inode != stat.st_ino or stat.st_size < position:
                position = 0
                inode = stat.st_ino
            with file_path.open(encoding="utf-8") as source:
                source.seek(position)
                while line := source.readline():
                    position = source.tell()
                    while running:
                        try:
                            client.xadd(stream, {"line": line.rstrip("\n")}, maxlen=10000, approximate=True)
                            break
                        except redis.RedisError:
                            client = redis.Redis.from_url(redis_url, decode_responses=True)
                            time.sleep(1)
        except (FileNotFoundError, PermissionError):
            time.sleep(1)


if __name__ == "__main__":
    collect(os.getenv("LOG_FILE", "/logs/app.jsonl"), os.getenv("REDIS_URL", "redis://localhost:6379/0"))
