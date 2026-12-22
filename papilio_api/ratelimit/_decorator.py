from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from contextvars import ContextVar
from dataclasses import dataclass
from functools import cache, wraps
from typing import TypeVar, cast

from ._http import exceeded
from ._rule import Rule, Take, quota_item
from .memory import Memory

_Handler = TypeVar("_Handler", bound=Callable[..., object])
_Key = Callable[..., str | int]
_Resolve = Callable[[str | Rule, str], Take]


@dataclass(slots=True)
class RequestLimits:
    request: object
    address: str
    resolve: _Resolve
    reject: Callable[..., object]
    route: Callable[..., tuple[str, str]]


current_limits: ContextVar[RequestLimits | None] = ContextVar("papilio_route_limits")


def route_limits(rolling: Callable[[str], Rule] | None = None) -> _Resolve:
    """Prepare a counter once per application and registered scope."""

    @cache
    def resolve(quota: str | Rule, scope: str) -> Take:
        if isinstance(quota, Rule):
            return quota.prepare(scope)
        backend = rolling or Memory().rolling
        rule = backend(quota)
        return rule.prepare(scope)

    return resolve


@dataclass(frozen=True, slots=True)
class Limit:
    quota: str | Rule
    key: _Key | None
    scope: str | None

    def __call__(self, handler: _Handler) -> _Handler:
        if isinstance(handler, type):
            raise TypeError("Set limits on the controller class and decorate individual handlers.")
        index = getattr(handler, "__papilio_limit_count__", 0)
        wrapped = bind_limits(handler, (self,), index=index)
        vars(wrapped)["__papilio_limit_count__"] = index + 1
        return wrapped


def rate_limit(quota: str | Rule, *, key: _Key | None = None, scope: str | None = None) -> Limit:
    """Declare a quota for a handler, controller or router."""
    if isinstance(quota, str):
        quota_item(quota)
    if scope == "":
        raise ValueError("A rate-limit scope cannot be empty.")
    return Limit(quota, key, scope)


def bind_limits(
    handler: _Handler, limits: Sequence[Limit], *, suffix: str | None = None, index: int = 0
) -> _Handler:
    """Bind the route once. Resolve the final mount prefix after routing."""
    call = cast(Callable[..., Awaitable[object]], handler)
    segments = suffix.count("/") if suffix else 0

    @wraps(handler)
    async def limited(*args: object, **kwargs: object) -> object:
        try:
            context = current_limits.get()
        except LookupError as error:
            raise RuntimeError("Install MemoryLimit or RedisLimit to use @rate_limit.") from error
        if context is not None:
            method, path = context.route(context.request)
            if suffix is None:
                path = f"{method}:{path}"
            elif segments:
                path = path.rsplit("/", segments)[0] or "/"
            for position, limit in enumerate(limits, index):
                name = limit.scope or (f"{path}:{position}" if position else path)
                identity = context.address
                if limit.key is not None:
                    value = (
                        limit.key(*args, **kwargs) if suffix is None else limit.key(context.request)
                    )
                    identity = str(value)
                take = context.resolve(limit.quota, name)
                result = await take(identity)
                if not result.allowed:
                    error = exceeded(result)
                    return context.reject(context.request, error)
        response = await call(*args, **kwargs)
        return response

    return cast(_Handler, limited)
