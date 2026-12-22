"""Resilient JSONL-to-Redis Streams collector."""

import json
import os
import time
from pathlib import Path

import redis


def collect(path: str, redis_url: str, stream: str = "logs:raw") -> None:
    """Tail a log file, reconnecting after rotation or Redis outages."""
    client = redis.Redis.from_url(redis_url, decode_responses=True)
    position = 0
    while True:
        file_path = Path(path)
        try:
            with file_path.open(encoding="utf-8") as source:
                source.seek(position)
                while line := source.readline():
                    position = source.tell()
                    try:
                        json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    while True:
                        try:
                            client.xadd(stream, {"line": line.rstrip("\n")}, maxlen=10000, approximate=True)
                            break
                        except redis.RedisError:
                            time.sleep(1)
        except FileNotFoundError:
            time.sleep(1)


if __name__ == "__main__":
    collect(os.getenv("LOG_FILE", "/logs/app.jsonl"), os.getenv("REDIS_URL", "redis://localhost:6379/0"))

