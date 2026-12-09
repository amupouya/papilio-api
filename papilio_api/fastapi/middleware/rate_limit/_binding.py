from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from papilio_api.errors import HTTPError, TooManyRequestsError
from papilio_api.ratelimit import Memory, Rule

from ..._native import NativeFastAPI, Request
from ...errors._handlers import handle_problem
from ._policy import RateLimit, client_address

if TYPE_CHECKING:
    from limits.aio.strategies import RateLimiter


def controller_limit_factory(
    app: NativeFastAPI,
    *,
    strategy: RateLimiter | None,
    key: Callable[[Request], str] | None,
) -> Callable[[str | Rule, str], RateLimit]:
    identity = client_address if key is None else key
    local: Memory | None = None

    def bind(quota: str | Rule, scope: str) -> RateLimit:
        nonlocal local
        if HTTPError not in app.exception_handlers:
            app.exception_handlers.setdefault(TooManyRequestsError, handle_problem)
        if isinstance(quota, str) and strategy is None:
            if local is None:
                local = Memory()
            quota = local.fixed(quota)
        return RateLimit(quota, strategy=strategy, scope=scope, key=identity)

    return bind
