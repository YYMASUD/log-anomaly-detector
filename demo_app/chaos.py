"""Failure injection state and ground-truth recording."""

from datetime import datetime, timezone
from pathlib import Path
import os
from threading import Lock

from storage.models import GroundTruthEvent, make_session_factory


SCENARIOS = {"db_timeout", "pool_exhausted", "slow_responses", "memory_leak", "auth_failures", "new_bug", "bad_deploy"}
_state: dict[str, bool] = {name: False for name in SCENARIOS}
_lock = Lock()
_memory_events = 0
_session_factory = None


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
        if name == "bad_deploy" and enabled:
            _state["bad_deploy_started_at"] = datetime.now(timezone.utc)  # type: ignore[assignment]
        event = datetime.now(timezone.utc).isoformat()
        with _ground_truth_path().open("a", encoding="utf-8") as output:
            output.write(f'{{"scenario":"{name}","enabled":{str(enabled).lower()},"time":"{event}"}}\n')
        _record_ground_truth(name, "on" if enabled else "off")
    return enabled


def _record_ground_truth(scenario: str, action: str) -> None:
    """Persist a scenario transition to PostgreSQL when configured."""
    global _session_factory
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        return
    try:
        if _session_factory is None:
            _session_factory = make_session_factory(database_url)
        with _session_factory.begin() as session:
            session.add(GroundTruthEvent(scenario=scenario, action=action, event_time=datetime.now(timezone.utc)))
    except Exception:
        _session_factory = None


def memory_event_count() -> int:
    """Increment and return the memory-leak scenario event count."""
    global _memory_events
    with _lock:
        _memory_events += 1
        return _memory_events


def reset_memory_events() -> None:
    """Reset memory-leak counters."""
    global _memory_events
    with _lock:
        _memory_events = 0


def is_enabled(name: str) -> bool:
    """Return whether a scenario is currently active."""
    with _lock:
        return _state.get(name, False)


def active_deployments() -> list[datetime]:
    """Return deployment start times recorded by this process."""
    value = _state.get("bad_deploy_started_at")
    return [value] if isinstance(value, datetime) else []
