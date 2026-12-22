import httpx
import pytest

from papilio_api.fastapi import FastAPI, Router, problem_handlers
from papilio_api.fastapi.inputs import Request
from papilio_api.fastapi.middleware import MemoryLimit
from papilio_api.ratelimit import rate_limit


def _client_key(request: Request) -> str:
    return request.headers["X-Test-Client"]


@pytest.mark.anyio
async def test_route_and_router_limits_keep_independent_scopes_and_callers() -> None:
    app = FastAPI(exception_handlers=problem_handlers())
    app.add_middleware(MemoryLimit)
    reports = rate_limit("1/minute", key=_client_key)
    router = Router(prefix="/reports", limits=[reports])

    async def list_reports() -> list[str]:
        return ["report"]

    router.add_api_route("", list_reports, methods=["GET"])

    @rate_limit("1/minute")
    async def export() -> list[str]:
        return ["export"]

    app.add_api_route("/export", export, methods=["GET"])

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
    app = FastAPI()
    app.add_middleware(MemoryLimit, quota="1/minute")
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
