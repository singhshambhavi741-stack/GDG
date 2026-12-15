from collections import defaultdict, deque
import os
from threading import Lock
import time
from typing import Any, Awaitable, Callable

from fastapi import Request
from fastapi.responses import JSONResponse


def parse_allowed_origins(raw: str | None = None) -> list[str]:
    """Parse comma-separated CORS origins from ALLOWED_ORIGINS env variable."""
    source = os.getenv("ALLOWED_ORIGINS", "") if raw is None else raw
    origins: list[str] = []
    for item in source.split(","):
        cleaned = item.strip().rstrip("/")
        if cleaned and cleaned != "*":
            origins.append(cleaned)
    return origins


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-IP sliding-window rate limiter."""

    def __init__(self, max_requests: int = 5, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, client_ip: str, scope: str) -> tuple[bool, int]:
        """Record a request if under limit; return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        key = (client_ip, scope)

        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
                return False, retry_after

            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


def get_client_ip(request: Request) -> str:
    """Return the direct peer IP address from the ASGI connection."""
    return request.client.host if request.client and request.client.host else "unknown"


class _PayloadTooLarge(Exception):
    pass


class SecurityHeadersAndBodyLimitMiddleware:
    """ASGI middleware enforcing max request body size and adding security headers."""

    def __init__(self, app: Any, max_body_bytes: int = 16 * 1024) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Awaitable[dict[str, Any]]],
        send: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers_list = scope.get("headers", [])
        content_length_raw: bytes | None = None
        for name, value in headers_list:
            if name.lower() == b"content-length":
                content_length_raw = value
                break

        async def send_with_security_headers(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                resp_headers = list(message.get("headers", []))
                existing = {k.lower() for k, _ in resp_headers}
                defaults = [
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"strict-origin-when-cross-origin"),
                ]
                for hdr_name, hdr_val in defaults:
                    if hdr_name not in existing:
                        resp_headers.append((hdr_name, hdr_val))
                message = {**message, "headers": resp_headers}
            await send(message)

        if content_length_raw is not None:
            try:
                content_length = int(content_length_raw.decode("ascii"))
            except (UnicodeDecodeError, ValueError):
                resp = JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid Content-Length header."},
                )
                await resp(scope, receive, send_with_security_headers)
                return

            if content_length > self.max_body_bytes:
                resp = JSONResponse(
                    status_code=413,
                    content={"detail": "Request body too large."},
                )
                await resp(scope, receive, send_with_security_headers)
                return

        received_bytes = 0

        async def limited_receive() -> dict[str, Any]:
            nonlocal received_bytes
            message = await receive()
            if message["type"] == "http.request":
                body_chunk = message.get("body", b"")
                received_bytes += len(body_chunk)
                if received_bytes > self.max_body_bytes:
                    raise _PayloadTooLarge()
            return message

        try:
            await self.app(scope, limited_receive, send_with_security_headers)
        except _PayloadTooLarge:
            resp = JSONResponse(
                status_code=413,
                content={"detail": "Request body too large."},
            )
            await resp(scope, receive, send_with_security_headers)
