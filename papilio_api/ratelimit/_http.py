from __future__ import annotations

from typing import TYPE_CHECKING

from papilio_api.errors import RateLimitMeta, TooManyRequestsError

from ._rule import Result, Rule

if TYPE_CHECKING:
    from .redis import ClientType


def redis_rule(quota: str | Rule, db: ClientType | None, prefix: str | None, /) -> Rule:
    if isinstance(quota, Rule):
        if db is not None or prefix is not None:
            raise ValueError("The quota already selects a Redis client and prefix.")
        return quota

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
    return backend.fixed(quota)


def exceeded(result: Result, /) -> TooManyRequestsError:
    meta: RateLimitMeta | None = None
    if result.limit is not None:
        meta = {"limit": result.limit}
        if result.remaining is not None:
            meta["remaining"] = result.remaining
    wait = (result.retry_after_ms + 999) // 1_000
    return TooManyRequestsError(retry_after=wait, meta=meta)
