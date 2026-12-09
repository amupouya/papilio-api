from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from papilio_api.ratelimit import Memory, Rule
from papilio_api.ratelimit._http import exceeded
from papilio_api.ratelimit.memory import native

from ..._native import Request

if TYPE_CHECKING:
    from limits.aio.strategies import RateLimiter


def client_address(request: Request) -> str:
    client = request.client
    return client.host if client is not None else "unknown"


class RateLimit:
    """Apply one quota to a route, router, or app."""

    def __init__(
        self,
        quota: str | Rule,
        *,
        strategy: RateLimiter | None = None,
        scope: str,
        key: Callable[[Request], str] = client_address,
    ) -> None:
        if isinstance(quota, str):
            quota = Memory().fixed(quota) if strategy is None else native(quota, strategy)
        self._take = quota.prepare(scope)
        self._key = key

    async def __call__(self, request: Request) -> None:
        identity = self._key(request)
        result = await self._take(identity)
        if not result.allowed:
            raise exceeded(result)
