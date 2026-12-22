from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from starlette.types import ASGIApp, Receive, Scope, Send

from papilio_api.errors import HTTPError, TooManyRequestsError
from papilio_api.ratelimit import Rule
from papilio_api.ratelimit._decorator import current_limits, route_limits
from papilio_api.ratelimit._http import redis_limits

from ..._native import Request, Response
from ...errors._envelope import error_response, handle_error
from ...errors._handlers import problem_response
from ._policy import RateLimit, client_address

if TYPE_CHECKING:
    from papilio_api.ratelimit.redis import ClientType


def _denied(request: Request, error: TooManyRequestsError) -> Response:
    if request.app.exception_handlers.get(HTTPError) is handle_error:
        return error_response(error)
    return problem_response(error)


class RateLimitMiddleware:
    """Apply one rate limit to the HTTP requests reaching the app."""

    def __init__(self, app: ASGIApp, *, limit: RateLimit | None) -> None:
        self.app = app
        self.limit = limit
        self._routes = route_limits()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        if self.limit is not None:
            try:
                await self.limit(request)
            except TooManyRequestsError as error:
                response = _denied(request, error)
                await response(scope, receive, send)
                return
        address = client_address(request)
        token = current_limits.set((request, address, self._routes, _denied))
        try:
            await self.app(scope, receive, send)
        finally:
            current_limits.reset(token)


class MemoryLimit(RateLimitMiddleware):
    """Limit the app using local memory."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        quota: str | Rule | None = None,
        scope: str = "http",
        key: Callable[[Request], str] = client_address,
    ) -> None:
        limit = RateLimit(quota, scope=scope, key=key) if quota is not None else None
        super().__init__(app, limit=limit)


class RedisLimit(RateLimitMiddleware):
    """Limit the app using a shared Redis quota."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        quota: str | Rule | None = None,
        db: ClientType | None = None,
        prefix: str | None = None,
        scope: str = "http",
        key: Callable[[Request], str] = client_address,
    ) -> None:
        selected, rolling = redis_limits(quota, db, prefix)
        limit = RateLimit(selected, scope=scope, key=key) if selected is not None else None
        super().__init__(app, limit=limit)
        self._routes = route_limits(rolling)
