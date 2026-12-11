from os import getenv
from uuid import uuid4

import httpx
import pytest

from papilio_api.fastapi import Controller, FastAPI, error_handlers, get, post
from papilio_api.fastapi.middleware import MemoryLimit
from papilio_api.ratelimit import Memory


@pytest.mark.anyio
async def test_routes_can_pick_a_rule_without_setting_an_app_strategy() -> None:
    memory = Memory()
    selected = memory.rolling("1/minute")

    class Auth(Controller):
        rate_limit = "1/minute"

        @get("/profile")
        async def profile(self) -> str:
            return "profile"

        @post("/login", rate_limit=selected)
        async def login(self) -> str:
            return "login"

        @post("/verify", rate_limit=selected)
        async def verify(self) -> str:
            return "verify"

    app = FastAPI(controllers=[Auth])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/profile")).status_code == 200
        assert (await client.post("/login")).status_code == 200
        assert (await client.post("/verify")).status_code == 200
        assert (await client.get("/profile")).status_code == 429
        denied = await client.post("/login")
        assert denied.status_code == 429
        assert denied.json()["meta"] == {"limit": 1, "remaining": 0}
        assert int(denied.headers["retry-after"]) > 0
        assert (await client.post("/verify")).status_code == 429


@pytest.mark.anyio
async def test_memory_middleware_is_optional_and_limits_the_app() -> None:
    class Reports(Controller):
        @get("/reports")
        async def reports(self) -> str:
            return "reports"

    app = FastAPI(controllers=[Reports])
    app.add_middleware(MemoryLimit, quota="1/minute")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/reports")).status_code == 200
        assert (await client.get("/reports")).status_code == 429


@pytest.mark.anyio
@pytest.mark.parametrize("envelope", [False, True])
async def test_redis_route_rules_share_quota_across_two_apps(envelope: bool) -> None:
    url = getenv("PAPILIO_TEST_REDIS_URL")
    if not url:
        pytest.skip("Set PAPILIO_TEST_REDIS_URL.")

    from papilio_redis import Client

    from papilio_api.ratelimit import Rule
    from papilio_api.ratelimit.redis import Redis

    def app_for(selected: Rule) -> FastAPI:
        class Auth(Controller):
            @post("/login", rate_limit=selected)
            async def login(self) -> str:
                return "login"

        return FastAPI(controllers=[Auth], exception_handlers=error_handlers() if envelope else {})

    prefix = f"test:{uuid4().hex}"
    async with Client.from_url(url) as first, Client.from_url(url) as second:
        left = Redis(first, prefix=prefix)
        right = Redis(second, prefix=prefix)
        first_app = app_for(left.multi("1/minute", "10/hour"))
        second_app = app_for(right.multi("1/minute", "10/hour"))
        first_transport = httpx.ASGITransport(app=first_app)
        second_transport = httpx.ASGITransport(app=second_app)
        async with (
            httpx.AsyncClient(transport=first_transport, base_url="http://test") as client,
            httpx.AsyncClient(transport=second_transport, base_url="http://test") as peer,
        ):
            assert (await client.post("/login")).status_code == 200
            denied = await peer.post("/login")

    assert denied.status_code == 429
    assert 0 < int(denied.headers["retry-after"]) <= 60
    if envelope:
        assert denied.headers["content-type"] == "application/json"
        assert denied.json() == {
            "success": False,
            "error": {"code": "too_many_requests", "detail": "Too Many Requests"},
        }
    else:
        assert denied.headers["content-type"] == "application/problem+json"
        assert denied.json().get("meta") is None
