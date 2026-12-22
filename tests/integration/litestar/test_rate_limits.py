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


@pytest.mark.anyio
@pytest.mark.parametrize("envelope", [False, True])
async def test_limit_decorator_uses_the_decoded_model(envelope: bool) -> None:
    from litestar.params import JSONBody
    from msgspec import Struct

    from papilio_api.litestar import post
    from papilio_api.ratelimit import rate_limit

    class Login(Struct):
        mobile: str

    def mobile(data: Login) -> str:
        return data.mobile

    @post("/login")
    @rate_limit("1/minute", body=mobile)
    async def login(data: JSONBody[Login]) -> str:
        return data.mobile

    app = Litestar(
        route_handlers=[login],
        middleware=[MemoryLimit(quota="5/minute")],
        exception_handlers=error_handlers() if envelope else None,
    )
    async with AsyncTestClient(app) as client:
        assert (await client.post("/login", json={})).status_code == 400
        first = {"mobile": "09123456789"}
        assert (await client.post("/login", json=first)).status_code == 201
        denied = await client.post("/login", json=first)
        assert denied.status_code == 429
        assert int(denied.headers["retry-after"]) > 0
        second = {"mobile": "09123456788"}
        assert (await client.post("/login", json=second)).status_code == 201
    if envelope:
        assert denied.json()["success"] is False
    else:
        assert denied.headers["content-type"] == "application/problem+json"


@pytest.mark.anyio
async def test_decorated_litestar_routes_share_redis_without_a_global_quota() -> None:
    url = getenv("PAPILIO_TEST_REDIS_URL")
    if not url:
        pytest.skip("Set PAPILIO_TEST_REDIS_URL.")

    from papilio_redis import Client

    from papilio_api.ratelimit import rate_limit

    prefix = uuid4().hex
    for status in (200, 429):

        @get("/summary")
        @rate_limit("1/minute")
        async def summary() -> str:
            return "summary"

        db = Client.from_url(url)
        app = Litestar(
            route_handlers=[summary],
            middleware=[RedisLimit(db=db, prefix=prefix)],
            on_shutdown=[db.aclose],
        )
        async with AsyncTestClient(app) as client:
            response = await client.get("/summary")
            assert response.status_code == status
    assert int(response.headers["retry-after"]) > 0
