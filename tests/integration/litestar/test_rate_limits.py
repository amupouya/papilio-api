from os import getenv
from uuid import uuid4

import pytest
from litestar.testing import AsyncTestClient

from papilio_api.litestar import Litestar, error_handlers, get
from papilio_api.litestar.middleware import MemoryLimit, RedisLimit


@get("/reports")
async def reports() -> str:
    return "reports"


@pytest.mark.anyio
async def test_litestar_memory_limit_returns_problem_details() -> None:
    app = Litestar(
        route_handlers=[reports],
        middleware=[MemoryLimit(quota="1/minute")],
    )
    async with AsyncTestClient(app) as client:
        assert (await client.get("/reports")).status_code == 200
        denied = await client.get("/reports")
    assert denied.status_code == 429
    assert denied.headers["content-type"] == "application/problem+json"
    assert denied.json()["meta"] == {"limit": 1, "remaining": 0}
    assert int(denied.headers["retry-after"]) > 0


@pytest.mark.anyio
@pytest.mark.parametrize("envelope", [False, True])
async def test_litestar_can_use_a_redis_algorithm(envelope: bool) -> None:
    url = getenv("PAPILIO_TEST_REDIS_URL")
    if not url:
        pytest.skip("Set PAPILIO_TEST_REDIS_URL.")

    from papilio_redis import Client

    from papilio_api.ratelimit.redis import Redis

    prefix = f"test:{uuid4().hex}"
    db = Client.from_url(url)
    redis = Redis(db, prefix=prefix)
    rule = redis.token("1/minute", burst=1)
    app = Litestar(
        route_handlers=[reports],
        middleware=[RedisLimit(quota=rule)],
        exception_handlers=error_handlers() if envelope else None,
        on_shutdown=[db.aclose],
    )
    async with AsyncTestClient(app) as client:
        assert (await client.get("/reports")).status_code == 200
        denied = await client.get("/reports")

    assert denied.status_code == 429
    assert int(denied.headers["retry-after"]) > 0
    if envelope:
        assert denied.headers["content-type"] == "application/json"
        assert denied.json()["error"]["meta"] == {"limit": 1, "remaining": 0}
    else:
        assert denied.headers["content-type"] == "application/problem+json"
        assert denied.json()["meta"] == {"limit": 1, "remaining": 0}
