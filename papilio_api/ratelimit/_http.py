from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from papilio_api.errors import RateLimitMeta, TooManyRequestsError

from ._rule import Result, Rule

if TYPE_CHECKING:
    from .redis import ClientType


def redis_limits(
    quota: str | Rule | None, db: ClientType | None, prefix: str | None, /
) -> tuple[Rule | None, Callable[[str], Rule] | None]:
    if isinstance(quota, Rule):
        if db is not None or prefix is not None:
            raise ValueError("The quota already selects a Redis client and prefix.")
        return quota, quota.rolling

    if db is None or prefix is None:
        raise ValueError("A Redis client and prefix are required for a string quota.")
    try:
        from .redis import Redis
    except ModuleNotFoundError as error:
        if error.name != "papilio_redis":
            raise
        raise ModuleNotFoundError(
            "Install papilio-api[rate-limit-redis] to use Redis rate limiting.",
            name="papilio_redis",
        ) from error
    backend = Redis(db, prefix=prefix)
    rule = backend.fixed(quota) if quota is not None else None
    return rule, backend.rolling


def exceeded(result: Result, /) -> TooManyRequestsError:
    meta: RateLimitMeta | None = None
    if result.limit is not None:
        meta = {"limit": result.limit}
        if result.remaining is not None:
            meta["remaining"] = result.remaining
    wait = (result.retry_after_ms + 999) // 1_000
    return TooManyRequestsError(retry_after=wait, meta=meta)
