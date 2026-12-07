from collections.abc import Callable
from math import ceil
from time import time
from typing import TYPE_CHECKING
from urllib.parse import quote

from papilio_api.errors import TooManyRequestsError

from ..._native import Request

if TYPE_CHECKING:
    from limits.aio.strategies import RateLimiter


def _client_address(request: Request) -> str:
    client = request.client
    return client.host if client is not None else "unknown"


class RateLimit:
    """Apply a native async limits strategy to requests in one scope."""

    def __init__(
        self,
        quota: str,
        *,
        strategy: "RateLimiter",
        scope: str,
        key: Callable[[Request], str] = _client_address,
    ) -> None:
        try:
            from limits import parse
        except ModuleNotFoundError as error:
            if error.name != "limits":
                raise
            raise ModuleNotFoundError(
                "Install papilio-api[fastapi-rate-limit] to use rate limiting.", name=error.name
            ) from error

        self._item = parse(quota)
        self._strategy = strategy
        # limits joins identifiers with slashes, so a scope must occupy one segment.
        self._scope = quote(scope, safe="")
        self._key = key

    async def __call__(self, request: Request) -> None:
        key = self._key(request)
        if await self._strategy.hit(self._item, self._scope, key):
            return

        stats = await self._strategy.get_window_stats(self._item, self._scope, key)
        retry_after = max(0, ceil(stats.reset_time - time()))
        raise TooManyRequestsError(
            retry_after=retry_after,
            meta={"limit": self._item.amount, "remaining": stats.remaining},
        )
