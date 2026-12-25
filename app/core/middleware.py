"""Bounded local throttling and request-scoped telemetry."""

import logging
from collections import OrderedDict
from math import ceil
from threading import Lock
from time import monotonic, perf_counter
from uuid import UUID, uuid4

from fastapi import Request
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import Settings
from app.core.exceptions import error_response

logger = logging.getLogger(__name__)


class RateLimiter:
    """One fixed window per peer and operation, oldest expiry first."""

    def __init__(self, settings: Settings) -> None:
        self.lock = Lock()
        self.window = settings.rate_window_seconds
        self.limits = {
            f"{settings.api_v1_prefix}/auth/{name}": getattr(settings, f"{name}_limit")
            for name in ("login", "register", "refresh")
        }
        self.entries: OrderedDict[tuple[str, str], tuple[float, int]] = OrderedDict()

    def retry_after(self, path: str, peer: str) -> int:
        limit = self.limits.get(path)
        if limit is None:
            return 0
        key = (path, peer)
        with self.lock:
            now = monotonic()
            while self.entries and next(iter(self.entries.values()))[0] <= now:
                self.entries.popitem(last=False)
            if key not in self.entries and len(self.entries) >= 10000:
                return ceil(next(iter(self.entries.values()))[0] - now)
            end, count = self.entries.get(key, (now + self.window, 0))
            if count >= limit:
                return ceil(end - now)
            self.entries[key] = (end, count + 1)
            return 0


class RequestGuard:
    """Handle failures inside CORS before the server can log exception details."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        if request.method == "POST":
            wait = request.app.state.limiter.retry_after(
                scope["path"], request.client.host if request.client else "unknown"
            )
            if wait:
                await error_response(
                    request,
                    "RATE_LIMITED",
                    "Too many requests.",
                    429,
                    {"Retry-After": str(wait)},
                )(scope, receive, send)
                return
        started = False

        async def track(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, track)
        except Exception:
            if started:
                raise RuntimeError("Request failed after headers") from None
            await error_response(
                request, "INTERNAL_SERVER_ERROR", "An unexpected error occurred.", 500
            )(scope, receive, send)


class RequestAudit:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start = perf_counter()
        supplied = Headers(scope=scope).get("X-Correlation-ID", "")
        try:
            cid = str(UUID(supplied))
            if supplied.lower() != cid:
                cid = str(uuid4())
        except ValueError:
            cid = str(uuid4())
        scope.setdefault("state", {})["correlation_id"] = cid
        status = 500

        async def respond(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["X-Correlation-ID"] = cid
                status = message["status"]
            await send(message)

        completed = False
        try:
            await self.app(scope, receive, respond)
            completed = status < 400
        finally:
            path = getattr(scope.get("route"), "path", "<unmatched>")
            method = scope["method"]
            logger.log(
                logging.INFO if completed else logging.WARNING,
                "correlation_id=%s method=%s path=%s status=%d "
                "duration_ms=%.3f result=%s",
                cid,
                method
                if method
                in {"GET", "POST", "HEAD", "PUT", "PATCH", "DELETE", "OPTIONS"}
                else "OTHER",
                path,
                status,
                (perf_counter() - start) * 1000,
                "completed" if completed else "failed",
            )
