"""HTTP middleware for security headers, limits, logging, and rate limiting."""

import json
import logging
import threading
import time
from collections import deque
from typing import Deque, Dict, Tuple

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("blackhole.web")

_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "img-src 'self' data: https://fastapi.tiangolo.com; "
        "connect-src 'self'; "
        "font-src 'self' https://cdn.jsdelivr.net data:; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "frame-ancestors 'none'"
    ),
}


class SlidingWindowRateLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window_seconds = max(1, window_seconds)
        self._lock = threading.Lock()
        self._events: Dict[str, Deque[float]] = {}

    def check(self, client_key: str) -> Tuple[bool, int]:
        if self.limit <= 0:
            return True, 0
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            events = self._events.setdefault(client_key, deque())
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= self.limit:
                retry_after = max(
                    1, int(events[0] + self.window_seconds - now) + 1
                )
                return False, retry_after
            events.append(now)
            if len(self._events) > 5000:
                stale = [
                    key
                    for key, bucket in self._events.items()
                    if not bucket or bucket[-1] <= cutoff
                ]
                for key in stale[:1000]:
                    self._events.pop(key, None)
            return True, 0


class WebMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        started = time.perf_counter()
        settings = request.app.state.settings
        path = request.url.path

        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > settings.max_body_bytes:
                    response = JSONResponse(
                        status_code=413,
                        content={"detail": "Request body is too large"},
                    )
                    self._add_headers(response, path)
                    self._log_request(request, response, started)
                    return response
            except ValueError:
                response = JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid Content-Length header"},
                )
                self._add_headers(response, path)
                self._log_request(request, response, started)
                return response

        if request.method != "OPTIONS" and path.startswith("/api/"):
            client_host = (
                request.client.host if request.client is not None else "unknown"
            )
            allowed, retry_after = request.app.state.rate_limiter.check(
                client_host
            )
            if not allowed:
                response = JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded"},
                    headers={"Retry-After": str(retry_after)},
                )
                self._add_headers(response, path)
                self._log_request(request, response, started)
                return response

        try:
            response = await call_next(request)
        except Exception:
            logger.exception("Unhandled error while processing request")
            response = JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"},
            )

        self._add_headers(response, path)
        self._log_request(request, response, started)
        return response

    @staticmethod
    def _add_headers(response, path: str) -> None:
        for name, value in _SECURITY_HEADERS.items():
            response.headers[name] = value
        if path.startswith("/assets/") and response.status_code == 200:
            response.headers["Cache-Control"] = (
                "public, max-age=31536000, immutable"
            )
        elif (
            response.headers.get("content-type", "").startswith("text/html")
            and "cache-control" not in response.headers
        ):
            response.headers["Cache-Control"] = "no-cache"

    @staticmethod
    def _log_request(request: Request, response, started: float) -> None:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        record = {
            "event": "request",
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": duration_ms,
            "client": (
                request.client.host if request.client is not None else "unknown"
            ),
        }
        logger.info(json.dumps(record, separators=(",", ":")))
