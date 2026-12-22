"""Failure injection state and ground-truth recording."""

from datetime import datetime, timezone
from pathlib import Path
import os
from threading import Lock


SCENARIOS = {"db_timeout", "pool_exhausted", "slow_responses", "memory_leak", "auth_failures", "new_bug", "bad_deploy"}
_state: dict[str, bool] = {name: False for name in SCENARIOS}
_lock = Lock()


def _ground_truth_path() -> Path:
    """Return a writable ground-truth path in local and container environments."""
    configured = Path(os.getenv("GROUND_TRUTH_FILE", "/logs/ground_truth.jsonl"))
    try:
        configured.parent.mkdir(parents=True, exist_ok=True)
        return configured
    except OSError:
        fallback = Path("data/ground_truth.jsonl")
        fallback.parent.mkdir(parents=True, exist_ok=True)
        return fallback


def set_scenario(name: str, enabled: bool) -> bool:
    """Toggle a known scenario and append its event to the ground-truth log."""
    if name not in SCENARIOS:
        raise KeyError(name)
    with _lock:
        _state[name] = enabled
        event = datetime.now(timezone.utc).isoformat()
        with _ground_truth_path().open("a", encoding="utf-8") as output:
            output.write(f'{{"scenario":"{name}","enabled":{str(enabled).lower()},"time":"{event}"}}\n')
    return enabled


def is_enabled(name: str) -> bool:
    """Return whether a scenario is currently active."""
    with _lock:
        return _state.get(name, False)
