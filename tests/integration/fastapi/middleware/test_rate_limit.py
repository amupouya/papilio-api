import httpx
import pytest
from limits.aio.storage import MemoryStorage
from limits.aio.strategies import FixedWindowRateLimiter

from papilio_api.fastapi import Depends, FastAPI, Router, problem_handlers
from papilio_api.fastapi.inputs import Request
from papilio_api.fastapi.middleware import RateLimit, RateLimitMiddleware


def _client_key(request: Request) -> str:
    return request.headers["X-Test-Client"]


@pytest.mark.anyio
async def test_route_and_router_limits_keep_independent_scopes_and_callers() -> None:
    storage = MemoryStorage()
    strategy = FixedWindowRateLimiter(storage)
    reports = RateLimit("1/minute", strategy=strategy, scope="reports", key=_client_key)
    exports = RateLimit("1/minute", strategy=strategy, scope="reports/archive", key=_client_key)
    app = FastAPI(exception_handlers=problem_handlers())
    router = Router(prefix="/reports", dependencies=[Depends(reports)])

    async def list_reports() -> list[str]:
        return ["report"]

    router.add_api_route("", list_reports, methods=["GET"])

    async def export() -> list[str]:
        return ["export"]

    app.add_api_route("/export", export, methods=["GET"], dependencies=[Depends(exports)])

    app.include_router(router)
    first_client = {"X-Test-Client": "archive/alpha"}
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        allowed = await client.get("/reports", headers=first_client)
        rejected = await client.get("/reports", headers=first_client)
        other_client = await client.get("/reports", headers={"X-Test-Client": "beta"})
        other_scope = await client.get("/export", headers={"X-Test-Client": "alpha"})

    assert (allowed.status_code, allowed.json()) == (200, ["report"])
    assert rejected.status_code == 429
    assert rejected.headers["content-type"] == "application/problem+json"
    assert 0 < int(rejected.headers["Retry-After"]) <= 60
    assert rejected.json()["meta"] == {"limit": 1, "remaining": 0}
    assert other_client.status_code == 200
    assert other_scope.status_code == 200


@pytest.mark.anyio
async def test_application_middleware_sends_a_problem_before_the_handler() -> None:
    storage = MemoryStorage()
    strategy = FixedWindowRateLimiter(storage)
    limit = RateLimit("1/minute", strategy=strategy, scope="api")
    app = FastAPI()
    app.add_middleware(RateLimitMiddleware, limit=limit)
    calls = 0

    async def reports() -> int:
        nonlocal calls
        calls += 1
        return calls

    app.add_api_route("/reports", reports, methods=["GET"])

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.get("/reports")
        second = await client.get("/reports")

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.headers["content-type"] == "application/problem+json"
    assert calls == 1
