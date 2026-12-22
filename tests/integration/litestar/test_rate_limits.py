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

    class Export(Struct):
        project: str

    def project(data: Export) -> str:
        return data.project

    @post("/export")
    @rate_limit("1/minute", key=project)
    async def export(data: JSONBody[Export]) -> str:
        return data.project

    app = Litestar(
        route_handlers=[export],
        middleware=[MemoryLimit(quota="5/minute")],
        exception_handlers=error_handlers() if envelope else None,
    )
    async with AsyncTestClient(app) as client:
        assert (await client.post("/export", json={})).status_code == 400
        first = {"project": "alpha"}
        assert (await client.post("/export", json=first)).status_code == 201
        denied = await client.post("/export", json=first)
        assert denied.status_code == 429
        assert int(denied.headers["retry-after"]) > 0
        second = {"project": "beta"}
        assert (await client.post("/export", json=second)).status_code == 201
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


@pytest.mark.anyio
async def test_nested_router_controller_and_route_limits() -> None:
    from litestar.params import FromPath

    from papilio_api.litestar import Controller, Router
    from papilio_api.ratelimit import rate_limit

    class Files(Controller):
        limits = [rate_limit("2/minute")]
        path = "/files"

        @get("/{item:int}")
        @rate_limit("1/minute")
        async def detail(self, item: FromPath[int]) -> int:
            return item

        @get("/recent")
        async def recent(self) -> str:
            return "ok"

    @get("/other")
    async def other() -> str:
        return "ok"

    routes = [
        Router(path=path, route_handlers=[Files, other], limits=[rate_limit("3/minute")])
        for path in ("/v1", "/v2")
    ]
    app = Litestar(route_handlers=routes, middleware=[MemoryLimit()])
    async with AsyncTestClient(app) as client:
        assert (await client.get("/v1/files/1")).status_code == 200
        assert (await client.get("/v1/files/2")).status_code == 429
        assert (await client.get("/v1/files/recent")).status_code == 429
        assert (await client.get("/v1/other")).status_code == 429
        assert (await client.get("/v2/files/2")).status_code == 200
