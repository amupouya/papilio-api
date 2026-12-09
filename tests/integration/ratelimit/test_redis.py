from os import getenv
from uuid import uuid4

import pytest
from anyio import create_task_group

from papilio_api.ratelimit import Take

pytest.importorskip("papilio_redis")
from papilio_redis import Client  # noqa: E402

from papilio_api.ratelimit.redis import Redis  # noqa: E402

_URL = getenv("PAPILIO_TEST_REDIS_URL")
pytestmark = pytest.mark.skipif(not _URL, reason="Set PAPILIO_TEST_REDIS_URL.")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_native_policies_share_quota_without_sharing_clients() -> None:
    assert _URL
    prefix = f"test:{uuid4().hex}"
    async with Client.from_url(_URL) as first, Client.from_url(_URL) as second:
        left = Redis(first, prefix=prefix)
        right = Redis(second, prefix=prefix)
        pairs = (
            (left.fixed("1/minute"), right.fixed("1/minute")),
            (left.sliding("1/minute"), right.sliding("1/minute")),
            (left.rolling("1/minute"), right.rolling("1/minute")),
            (left.token("1/minute", burst=1), right.token("1/minute", burst=1)),
            (left.multi("1/minute", "2/hour"), right.multi("1/minute", "2/hour")),
        )

        for before, after in pairs:
            take = before.prepare("route")
            other = after.prepare("route")
            assert (await take("alice")).allowed
            denied = await other("alice")
            assert not denied.allowed
            assert 0 < denied.retry_after_ms <= 120_000
            assert (await other("bob")).allowed
            separate = after.prepare("other-route")
            assert (await separate("alice")).allowed


@pytest.mark.anyio
async def test_concurrent_checks_share_one_atomic_window() -> None:
    assert _URL
    prefix = f"test:{uuid4().hex}"
    async with Client.from_url(_URL) as first, Client.from_url(_URL) as second:
        verdicts: list[bool] = []
        left = Redis(first, prefix=prefix).fixed("3/minute").prepare("orders")
        right = Redis(second, prefix=prefix).fixed("3/minute").prepare("orders")

        async def hit(take: Take) -> None:
            decision = await take("alice")
            verdicts.append(decision.allowed)

        async with create_task_group() as tasks:
            for index in range(10):
                tasks.start_soon(hit, left if index % 2 else right)

        assert len(verdicts) == 10
        assert sum(verdicts) == 3
