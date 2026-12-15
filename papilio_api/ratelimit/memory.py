from __future__ import annotations

from math import ceil
from time import time
from typing import TYPE_CHECKING
from urllib.parse import quote

from ._rule import Decision, Rule, Take, quota_item

if TYPE_CHECKING:
    from limits.aio.strategies import RateLimiter


class Memory:
    """Build local quotas without opening a connection."""

    def __init__(self) -> None:
        try:
            from limits.aio.storage import MemoryStorage
        except ModuleNotFoundError as error:
            if error.name != "limits":
                raise
            raise ModuleNotFoundError(
                "Install papilio-api[rate-limit] to use rate limiting.",
                name="limits",
            ) from error

        self._storage = MemoryStorage()

    def fixed(self, quota: str, /) -> Rule:
        from limits.aio.strategies import FixedWindowRateLimiter

        limiter = FixedWindowRateLimiter(self._storage)
        return native(quota, limiter)

    def sliding(self, quota: str, /) -> Rule:
        from limits.aio.strategies import SlidingWindowCounterRateLimiter

        limiter = SlidingWindowCounterRateLimiter(self._storage)
        return native(quota, limiter)

    def rolling(self, quota: str, /) -> Rule:
        from limits.aio.strategies import MovingWindowRateLimiter

        limiter = MovingWindowRateLimiter(self._storage)
        return native(quota, limiter)


def native(quota: str, strategy: RateLimiter, /) -> Rule:
    """Preserve existing native limits strategies and their storage."""
    item = quota_item(quota)
    allowed = Decision(True, item.amount)

    def prepare(scope: str) -> Take:
        namespace = quote(scope, safe="")

        async def take(subject: str) -> Decision:
            if await strategy.hit(item, namespace, subject):
                return allowed
            reset, remaining = await strategy.get_window_stats(item, namespace, subject)
            milliseconds = ceil((reset - time()) * 1000)
            wait = max(0, milliseconds)
            return Decision(False, item.amount, remaining, wait)

        return take

    return Rule(prepare)
