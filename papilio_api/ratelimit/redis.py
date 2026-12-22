from datetime import timedelta
from typing import TypeAlias
from urllib.parse import quote

from papilio_redis import Client, ClusterClient
from papilio_redis.algo import (
    FixedQuota,
    FixedWindow,
    MultiLimit,
    SlidingCounter,
    SlidingLog,
    TokenBucket,
)

from ._rule import Decision, Rule, Take, quota_item

ClientType: TypeAlias = Client[bytes] | Client[str] | ClusterClient[bytes] | ClusterClient[str]


class Redis:
    """Redis and Valkey quotas using a caller-owned Papilio Redis client."""

    def __init__(self, db: ClientType, /, *, prefix: str) -> None:
        if not prefix:
            raise ValueError("A Redis quota prefix is required.")
        self._db = db
        self._prefix = quote(prefix, safe="")

    def fixed(self, quota: str, /) -> Rule:
        return self._window(quota, FixedWindow)

    def sliding(self, quota: str, /) -> Rule:
        return self._window(quota, SlidingCounter)

    def rolling(self, quota: str, /) -> Rule:
        return self._window(quota, SlidingLog)

    def _window(
        self, quota: str, policy: type[FixedWindow | SlidingCounter | SlidingLog], /
    ) -> Rule:
        item = quota_item(quota)
        seconds = item.get_expiry()
        period = timedelta(seconds=seconds)
        config = f"{item.amount}/{seconds}"

        def prepare(scope: str) -> Take:
            prefix = self._key(scope, config)
            window = policy(self._db, prefix=prefix, limit=item.amount, period=period)
            return window.take

        return Rule(prepare, self.rolling)

    def token(self, quota: str, /, *, burst: int) -> Rule:
        item = quota_item(quota)
        if burst < 1:
            raise ValueError("Burst must be positive.")
        seconds = item.get_expiry()
        period = timedelta(seconds=seconds)
        config = f"{item.amount}/{seconds}/{burst}"

        def prepare(scope: str) -> Take:
            prefix = self._key(scope, config)
            bucket = TokenBucket(
                self._db, prefix=prefix, rate=item.amount, period=period, burst=burst
            )
            return bucket.take

        return Rule(prepare, self.rolling)

    def multi(self, *quotas: str) -> Rule:
        if not 1 <= len(quotas) <= 16:
            raise ValueError("Provide one to sixteen quotas.")
        items = tuple(quota_item(quota) for quota in quotas)
        limits: list[FixedQuota] = []
        parts: list[str] = []
        for item in items:
            seconds = item.get_expiry()
            period = timedelta(seconds=seconds)
            quota = FixedQuota(item.amount, period)
            limits.append(quota)
            parts.append(f"{item.amount}/{seconds}")
        rules = tuple(limits)
        config = ",".join(parts)

        def prepare(scope: str) -> Take:
            prefix = self._key(scope, config)
            combined = MultiLimit(self._db, prefix=prefix, quotas=rules)

            async def take(subject: str) -> Decision:
                result = await combined.take(subject)
                return Decision(result.allowed, None, retry_after_ms=result.retry_after_ms)

            return take

        return Rule(prepare, self.rolling)

    def _key(self, scope: str, config: str, /) -> str:
        return f"papilio:limit:{self._prefix}:{quote(scope, safe='')}:{config}"
