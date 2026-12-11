from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from starlette.applications import Starlette
from starlette.types import ASGIApp, Receive, Scope, Send

from papilio_api.errors import HTTPError, TooManyRequestsError
from papilio_api.ratelimit import Rule
from papilio_api.ratelimit._http import redis_rule

from ..._native import Request
from ...errors._envelope import error_response, handle_error
from ...errors._handlers import problem_response
from ._policy import RateLimit, client_address

if TYPE_CHECKING:
    from papilio_api.ratelimit.redis import ClientType


class RateLimitMiddleware:
    """Apply one rate limit to the HTTP requests reaching the app."""

    def __init__(self, app: ASGIApp, *, limit: RateLimit) -> None:
        self.app = app
        self.limit = limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            request = Request(scope)
            try:
                await self.limit(request)
            except TooManyRequestsError as error:
                app: Starlette | None = scope.get("app")
                if app is not None and app.exception_handlers.get(HTTPError) is handle_error:
                    response = error_response(error)
                else:
                    response = problem_response(error)
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)


class MemoryLimit(RateLimitMiddleware):
    """Limit the app using local memory."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        quota: str | Rule,
        scope: str = "http",
        key: Callable[[Request], str] = client_address,
    ) -> None:
        limit = RateLimit(quota, scope=scope, key=key)
        super().__init__(app, limit=limit)


class RedisLimit(RateLimitMiddleware):
    """Limit the app using a shared Redis quota."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        quota: str | Rule,
        db: ClientType | None = None,
        prefix: str | None = None,
        scope: str = "http",
        key: Callable[[Request], str] = client_address,
    ) -> None:
        selected = redis_rule(quota, db, prefix)
        limit = RateLimit(selected, scope=scope, key=key)
        super().__init__(app, limit=limit)
