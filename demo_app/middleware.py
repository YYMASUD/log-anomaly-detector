"""Request timing middleware for structured demo logs."""

import time
import uuid

from starlette.requests import Request
from starlette.responses import Response


async def timed_request(request: Request, call_next, emit) -> Response:
    """Attach a request ID and emit accurate latency after each request."""
    started = time.perf_counter()
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    response = await call_next(request)
    service = {"login": "auth", "products": "catalog", "cart": "catalog", "checkout": "payment"}.get(
        request.url.path.strip("/").split("/")[-1], "demo")
    emit("INFO", "request completed", request_id, service, (time.perf_counter() - started) * 1000)
    response.headers["X-Request-ID"] = request_id
    return response
