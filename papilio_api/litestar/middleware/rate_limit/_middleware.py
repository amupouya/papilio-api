from __future__ import annotations

from collections.abc import Callable
from functools import cache
from typing import TYPE_CHECKING, cast

from litestar import Router
from litestar.datastructures import State
from litestar.enums import ScopeType
from litestar.handlers import HTTPRouteHandler
from litestar.middleware import ASGIMiddleware
from litestar.response.base import ASGIResponse
from litestar.serialization import encode_json
from litestar.types import ASGIApp, Receive, Scope, Send
from litestar.utils.path import join_paths

from papilio_api.errors import TooManyRequestsError
from papilio_api.ratelimit import Memory, Rule
from papilio_api.ratelimit._decorator import Limit, RequestLimits, current_limits, route_limits
from papilio_api.ratelimit._http import exceeded, redis_limits

from ..._native import Request, Response
from ...errors._envelope import error_body, uses_error_handlers

if TYPE_CHECKING:
    from papilio_api.ratelimit.redis import ClientType

_HTTPRequest = Request[object, object, State]


def _address(request: _HTTPRequest) -> str:
    client = request.client
    return client.host if client is not None else "unknown"


def _content(request: _HTTPRequest, error: TooManyRequestsError) -> tuple[object, str]:
    if uses_error_handlers(request.app):
        return error_body(error), "application/json"
    return error.to_problem(), "application/problem+json"


def _denied(request: _HTTPRequest, error: TooManyRequestsError) -> Response[object]:
    content, media_type = _content(request, error)
    return Response(
        content, status_code=error.status_code.value, headers=error.headers, media_type=media_type
    )


def _route(request: _HTTPRequest) -> tuple[str, str]:
    return request.method, request.scope["path_template"]


def _response(request: _HTTPRequest, error: TooManyRequestsError) -> ASGIResponse:
    content, media_type = _content(request, error)
    body = encode_json(content)
    headers = error.headers.items() if error.headers is not None else None
    return ASGIResponse(
        body=body,
        status_code=error.status_code.value,
        headers=headers,
        media_type=media_type,
        is_head_response=request.method == "HEAD",
    )


def _groups(handler: HTTPRouteHandler) -> list[tuple[str, Limit]]:
    path = "/"
    rules: list[tuple[str, Limit]] = []
    layers = cast(list[Router], handler.ownership_layers[:-1])
    for layer in layers:
        path = join_paths([path, layer.path])
        limits = layer.opt.get("papilio_limits", ())
        for index, limit in enumerate(limits):
            name = limit.scope or (f"{path}:{index}" if index else path)
            rules.append((name, limit))
    return rules


class RateLimitMiddleware(ASGIMiddleware):
    """Apply a prepared quota to HTTP requests."""

    scopes = (ScopeType.HTTP,)

    def __init__(
        self,
        *,
        quota: str | Rule | None = None,
        scope: str = "http",
        key: Callable[[_HTTPRequest], str] = _address,
    ) -> None:
        if isinstance(quota, str):
            quota = Memory().fixed(quota)
        self._take = quota.prepare(scope) if quota is not None else None
        self._routes = route_limits()
        self._key = key
        self._groups = cache(_groups)

    async def handle(self, scope: Scope, receive: Receive, send: Send, next_app: ASGIApp) -> None:
        request = _HTTPRequest(scope)
        if self._take is not None:
            identity = self._key(request)
            result = await self._take(identity)
            if not result.allowed:
                error = exceeded(result)
                response = _response(request, error)
                await response(scope, receive, send)
                return
        address = _address(request)
        for name, limit in self._groups(scope["route_handler"]):
            value = address if limit.key is None else limit.key(request)
            identity = str(value)
            take = self._routes(limit.quota, name)
            result = await take(identity)
            if not result.allowed:
                error = exceeded(result)
                response = _response(request, error)
                await response(scope, receive, send)
                return

        context = RequestLimits(request, address, self._routes, _denied, _route)
        token = current_limits.set(context)
        try:
            await next_app(scope, receive, send)
        finally:
            current_limits.reset(token)


class MemoryLimit(RateLimitMiddleware):
    """Limit the app using local memory."""


class RedisLimit(RateLimitMiddleware):
    """Limit the app using a shared Redis quota."""

    def __init__(
        self,
        *,
        quota: str | Rule | None = None,
        db: ClientType | None = None,
        prefix: str | None = None,
        scope: str = "http",
        key: Callable[[_HTTPRequest], str] = _address,
    ) -> None:
        selected, rolling = redis_limits(quota, db, prefix)
        super().__init__(quota=selected, scope=scope, key=key)
        self._routes = route_limits(rolling)
