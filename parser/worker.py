"""Redis Streams parser worker."""

import json
import os
import time
import signal
from pathlib import Path

import redis

from parser.template_miner import TemplateMiner
from storage.models import ParsedLog, make_session_factory


def run(redis_url: str, database_url: str, group: str = "parser") -> None:
    """Consume raw log events, mask/parse them, persist them, and publish parsed events."""
    client = redis.Redis.from_url(redis_url, decode_responses=True)
    try:
        client.xgroup_create("logs:raw", group, id="0", mkstream=True)
    except redis.ResponseError as error:
        if "BUSYGROUP" not in str(error):
            raise
    sessions = make_session_factory(database_url)
    miner = TemplateMiner(Path(os.getenv("DRAIN_STATE_FILE", "models/drain_state.json")))
    running = True
    def shutdown(*_args: object) -> None:
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    while running:
        messages = client.xreadgroup(group, "parser-1", {"logs:raw": ">"}, count=50, block=1000)
        for _, entries in messages:
            for message_id, values in entries:
                try:
                    event = json.loads(values["line"])
                    parsed = miner.parse(event)
                    with sessions.begin() as session:
                        session.add(ParsedLog(template_id=parsed.template_id, template=parsed.template,
                                              level=str(event.get("level", "INFO")), service=str(event.get("service", "unknown")),
                                              request_id=str(event.get("request_id", "")), parameters=list(parsed.parameters),
                                              payload=parsed.raw))
                    client.xadd("logs:parsed", {"event": json.dumps({"timestamp": event.get("timestamp"),
                               "template_id": parsed.template_id,
                               "template": parsed.template, "level": event.get("level", "INFO"),
                               "service": event.get("service", "unknown"),
                               "request_id": event.get("request_id"), "parameters": list(parsed.parameters)})})
                except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                    pass
                finally:
                    client.xack("logs:raw", group, message_id)
    client.close()

if __name__ == "__main__":
    while True:
        try:
            run(os.getenv("REDIS_URL", "redis://localhost:6379/0"), os.getenv("DATABASE_URL", "sqlite:///logs.db"))
        except (redis.RedisError, OSError):
            time.sleep(2)
