from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from starlette.types import ASGIApp, Receive, Scope, Send

from papilio_api.errors import HTTPError, TooManyRequestsError
from papilio_api.ratelimit import Memory, Rule
from papilio_api.ratelimit._decorator import RequestLimits, current_limits, route_limits
from papilio_api.ratelimit._http import exceeded, redis_limits

from ..._native import Request, Response
from ...errors._envelope import error_response, handle_error
from ...errors._handlers import problem_response

if TYPE_CHECKING:
    from papilio_api.ratelimit.redis import ClientType


def client_address(request: Request) -> str:
    client = request.client
    return client.host if client is not None else "unknown"


def _route(request: Request) -> tuple[str, str]:
    scope = request.scope
    details = scope.get("fastapi", {}).get("effective_route_context") or scope["route"]
    return request.method, details.path_format


def _denied(request: Request, error: TooManyRequestsError) -> Response:
    if request.app.exception_handlers.get(HTTPError) is handle_error:
        return error_response(error)
    return problem_response(error)


class RateLimitMiddleware:
    """Apply one rate limit to the HTTP requests reaching the app."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        quota: str | Rule | None = None,
        scope: str = "http",
        key: Callable[[Request], str] = client_address,
        enabled: bool = True,
    ) -> None:
        self.app = app
        self.enabled = enabled
        if isinstance(quota, str):
            quota = Memory().fixed(quota)
        self._take = quota.prepare(scope) if quota is not None else None
        self._key = key
        self._routes = route_limits()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        context = None
        if self.enabled:
            request = Request(scope)
            if self._take is not None:
                identity = self._key(request)
                result = await self._take(identity)
                if not result.allowed:
                    error = exceeded(result)
                    response = _denied(request, error)
                    await response(scope, receive, send)
                    return
            address = client_address(request)
            context = RequestLimits(request, address, self._routes, _denied, _route)
        token = current_limits.set(context)
        try:
            await self.app(scope, receive, send)
        finally:
            current_limits.reset(token)


class MemoryLimit(RateLimitMiddleware):
    """Limit the app using local memory."""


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
        super().__init__(app, quota=selected, scope=scope, key=key)
        self._routes = route_limits(rolling)
