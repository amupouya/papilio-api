from collections.abc import Callable
from typing import TYPE_CHECKING

from papilio_api.errors import HTTPError, TooManyRequestsError

from ..._native import NativeFastAPI, Request
from ...errors._handlers import handle_problem
from ._policy import RateLimit, client_address

if TYPE_CHECKING:
    from limits.aio.strategies import RateLimiter


def _memory_strategy() -> "RateLimiter":
    try:
        from limits.aio.storage import MemoryStorage
        from limits.aio.strategies import FixedWindowRateLimiter
    except ModuleNotFoundError as error:
        if error.name != "limits":
            raise
        raise ModuleNotFoundError(
            "Install papilio-api[fastapi-rate-limit] to use rate limiting.", name=error.name
        ) from error

    storage = MemoryStorage()
    return FixedWindowRateLimiter(storage)


def controller_limit_factory(
    app: NativeFastAPI,
    *,
    strategy: "RateLimiter | None",
    key: Callable[[Request], str] | None,
) -> Callable[[str, str], RateLimit]:
    identity = client_address if key is None else key

    def bind(quota: str, scope: str) -> RateLimit:
        nonlocal strategy
        if strategy is None:
            strategy = _memory_strategy()
        if HTTPError not in app.exception_handlers:
            app.exception_handlers.setdefault(TooManyRequestsError, handle_problem)
        return RateLimit(quota, strategy=strategy, scope=scope, key=identity)

    return bind
