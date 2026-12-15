from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from litestar.datastructures import State
from litestar.enums import ScopeType
from litestar.middleware import ASGIMiddleware
from litestar.response.base import ASGIResponse
from litestar.serialization import encode_json
from litestar.types import ASGIApp, Receive, Scope, Send

from papilio_api.ratelimit import Memory, Rule
from papilio_api.ratelimit._http import exceeded, redis_rule

from ..._native import Request
from ...errors._envelope import error_body, uses_error_handlers

if TYPE_CHECKING:
    from papilio_api.ratelimit.redis import ClientType

_HTTPRequest = Request[object, object, State]


def _address(request: _HTTPRequest) -> str:
    client = request.client
    return client.host if client is not None else "unknown"


class RateLimitMiddleware(ASGIMiddleware):
    """Apply a prepared quota to HTTP requests."""

    scopes = (ScopeType.HTTP,)

    def __init__(
        self,
        *,
        quota: str | Rule,
        scope: str = "http",
        key: Callable[[_HTTPRequest], str] = _address,
    ) -> None:
        if isinstance(quota, str):
            quota = Memory().fixed(quota)
        self._take = quota.prepare(scope)
        self._key = key

    async def handle(self, scope: Scope, receive: Receive, send: Send, next_app: ASGIApp) -> None:
        request = _HTTPRequest(scope)
        identity = self._key(request)
        result = await self._take(identity)
        if result.allowed:
            await next_app(scope, receive, send)
            return

        error = exceeded(result)
        if uses_error_handlers(request.app):
            payload = error_body(error)
            body = encode_json(payload)
            media_type = "application/json"
        else:
            problem = error.to_problem()
            body = encode_json(problem)
            media_type = "application/problem+json"
        headers = error.headers.items() if error.headers is not None else None
        response = ASGIResponse(
            body=body,
            status_code=error.status_code.value,
            headers=headers,
            media_type=media_type,
            is_head_response=request.method == "HEAD",
        )
        await response(scope, receive, send)


class MemoryLimit(RateLimitMiddleware):
    """Limit the app using local memory."""


class RedisLimit(RateLimitMiddleware):
    """Limit the app using a shared Redis quota."""

    def __init__(
        self,
        *,
        quota: str | Rule,
        db: ClientType | None = None,
        prefix: str | None = None,
        scope: str = "http",
        key: Callable[[_HTTPRequest], str] = _address,
    ) -> None:
        selected = redis_rule(quota, db, prefix)
        super().__init__(quota=selected, scope=scope, key=key)
