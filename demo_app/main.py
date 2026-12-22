"""Small shop-like FastAPI service used to generate realistic logs."""

import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException

from demo_app.chaos import SCENARIOS, is_enabled, memory_event_count, reset_memory_events, set_scenario


class JsonFileHandler(logging.Handler):
    """Write already-formatted JSON records to a rotating-friendly append-only file."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            path = Path(os.getenv("LOG_DIR", "/logs")) / "app.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = getattr(record, "payload", {"message": record.getMessage()})
            with path.open("a", encoding="utf-8") as output:
                output.write(json.dumps(payload) + "\n")
        except OSError:
            return


logger = logging.getLogger("demo_app")
logger.setLevel(logging.INFO)
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
    logger.addHandler(JsonFileHandler())
app = FastAPI(title="Log Anomaly Detector Demo")


@app.middleware("http")
async def request_timing(request, call_next):
    """Emit a completion event with the measured request latency."""
    started = time.perf_counter()
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    response = await call_next(request)
    service = {"login": "auth", "products": "catalog", "cart": "catalog", "checkout": "payment"}.get(
        request.url.path.strip("/").split("/")[-1], "demo")
    emit("INFO", "request completed", request_id, service, (time.perf_counter() - started) * 1000)
    response.headers["X-Request-ID"] = request_id
    return response


def emit(level: str, message: str, request_id: str, service: str = "catalog", latency_ms: float = 0.0) -> None:
    """Emit a structured application event to stdout and the log file."""
    payload = {"timestamp": datetime.now(timezone.utc).isoformat(), "level": level, "service": service,
               "message": message, "request_id": request_id, "latency_ms": round(latency_ms, 2)}
    logger.log(getattr(logging, level), message, extra={"payload": payload})


@app.get("/health")
def health() -> dict[str, str]:
    """Return service health."""
    return {"status": "ok"}


@app.post("/login")
def login(user: str = "demo", password: str = "demo") -> dict[str, str]:
    """Authenticate the demo user."""
    request_id = str(uuid.uuid4())
    if is_enabled("auth_failures") or password != "demo":
        emit("ERROR", "authentication failed", request_id, "auth")
        raise HTTPException(401, "invalid credentials")
    emit("INFO", "authentication succeeded", request_id, "auth")
    return {"token": "demo-token", "user": user}


@app.get("/products")
def products() -> list[dict[str, object]]:
    """List demo products."""
    request_id = str(uuid.uuid4())
    if is_enabled("slow_responses"):
        time.sleep(0.25)
    if is_enabled("db_timeout"):
        emit("ERROR", "database connection timeout", request_id, "catalog")
    elif is_enabled("memory_leak"):
        count = memory_event_count()
        if count >= 5:
            emit("CRITICAL", "out of memory: heap allocation failed", request_id, "catalog")
            raise HTTPException(503, "memory exhausted")
        emit("WARNING", f"memory usage increasing rapidly allocation={count}", request_id, "catalog")
    else:
        emit("INFO", "products listed", request_id)
    return [{"id": 1, "name": "Notebook", "price": 12.0}]


@app.get("/cart")
def cart() -> dict[str, object]:
    """Return the demo cart."""
    request_id = str(uuid.uuid4())
    if is_enabled("bad_deploy"):
        emit("ERROR", "deployment checkout-v2 introduced payment regression", request_id, "payment")
    emit("INFO", "cart loaded", request_id)
    return {"items": []}


@app.post("/checkout")
def checkout() -> dict[str, str]:
    """Complete a demo checkout or emit an injected payment failure."""
    request_id = str(uuid.uuid4())
    if is_enabled("db_timeout"):
        emit("ERROR", "database connection timeout", request_id, "payment")
        raise HTTPException(504, "payment database timeout")
    if is_enabled("pool_exhausted"):
        emit("ERROR", "connection pool exhausted", request_id, "payment")
        raise HTTPException(503, "payment unavailable")
    if is_enabled("new_bug"):
        emit("CRITICAL", "UnexpectedCheckoutStateException\nTraceback (most recent call last):\n  checkout", request_id, "payment")
        raise HTTPException(500, "checkout failed")
    if is_enabled("bad_deploy"):
        emit("ERROR", "deployment regression: payment validation failed", request_id, "payment")
        raise HTTPException(500, "deployed checkout regression")
    emit("INFO", "checkout completed", request_id, "payment")
    return {"status": "paid"}


@app.post("/chaos/{scenario}/{action}")
def chaos(scenario: str, action: str, x_admin_token: str | None = Header(default=None)) -> dict[str, object]:
    """Enable or disable a failure scenario."""
    if x_admin_token != os.getenv("ADMIN_TOKEN", "local-dev-token"):
        raise HTTPException(403, "admin token required")
    if scenario not in SCENARIOS or action not in {"on", "off"}:
        raise HTTPException(404, "unknown scenario or action")
    enabled = set_scenario(scenario, action == "on")
    if enabled and scenario == "bad_deploy":
        emit("INFO", "deployment started version=checkout-v2", str(uuid.uuid4()), "payment")
    if not enabled and scenario == "memory_leak":
        reset_memory_events()
    return {"scenario": scenario, "enabled": enabled}
