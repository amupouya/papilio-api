from __future__ import annotations

from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from functools import cache, wraps
from hashlib import sha256
from typing import ParamSpec, TypeVar, cast

from ._http import exceeded
from ._rule import Rule, Take, quota_item
from .memory import Memory

_P = ParamSpec("_P")
_T = TypeVar("_T")
_Handler = Callable[_P, Awaitable[_T]]
_Key = Callable[..., str | int]
_Resolve = Callable[[str | Rule, str], Take]
current_limits: ContextVar[tuple[object, str, _Resolve, Callable[..., object]]] = ContextVar(
    "papilio_route_limits"
)


def route_limits(rolling: Callable[[str], Rule] | None = None) -> _Resolve:
    """Cache prepared rules per application, never per request or identity."""

    @cache
    def resolve(quota: str | Rule, scope: str) -> Take:
        if isinstance(quota, Rule):
            return quota.prepare(scope)
        backend = rolling or Memory().rolling
        rule = backend(quota)
        return rule.prepare(scope)

    return resolve


def rate_limit(
    quota: str | Rule,
    *,
    body: _Key | None = None,
    key: _Key | None = None,
    scope: str | None = None,
) -> Callable[[_Handler[_P, _T]], _Handler[_P, _T]]:
    """Limit an async endpoint by client address, request key, or validated data."""
    if body is not None and key is not None:
        raise ValueError("Choose either body or key.")
    if isinstance(quota, str):
        quota_item(quota)
    if scope == "":
        raise ValueError("A rate-limit scope cannot be empty.")

    def decorate(handler: _Handler[_P, _T]) -> _Handler[_P, _T]:
        source = "body" if body is not None else "key" if key is not None else "ip"
        selector = body if body is not None else key
        index = getattr(handler, "__papilio_limit_count__", 0)
        name = scope or f"{handler.__module__}.{handler.__qualname__}:{source}:{index}"

        @wraps(handler)
        async def limited(*args: _P.args, **kwargs: _P.kwargs) -> _T:
            context = current_limits.get(None)
            if context is None:
                raise RuntimeError("Install MemoryLimit or RedisLimit to use @rate_limit.")
            request, identity, resolve, reject = context
            if selector is not None:
                value = selector(kwargs["data"] if body is not None else request)
                # Keep submitted values such as phone numbers out of Redis key names.
                subject = str(value).encode()
                identity = sha256(subject).hexdigest()
            check = resolve(quota, name)
            result = await check(identity)
            if not result.allowed:
                error = exceeded(result)
                denied = reject(request, error)
                return cast(_T, denied)
            response = await handler(*args, **kwargs)
            return response

        vars(limited)["__papilio_limit_count__"] = index + 1
        return limited

    return decorate
