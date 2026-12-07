import httpx
import pytest
from limits.aio.storage import MemoryStorage
from limits.aio.strategies import FixedWindowRateLimiter

from papilio_api.fastapi import Controller, Depends, FastAPI, get, post, query
from papilio_api.fastapi.inputs import Request


class Reports(Controller):
    path = "/reports"
    rate_limit = "1/minute"

    @get("")
    async def list_reports(self) -> list[str]:
        return ["daily"]

    @get("/daily")
    async def daily(self) -> str:
        return "daily"

    @post("/export", rate_limit="1/minute")
    @query("/export", rate_limit="1/minute")
    async def export(self) -> str:
        return "queued"


@pytest.mark.anyio
async def test_controller_shares_its_default_and_overrides_only_the_declared_method() -> None:
    app = FastAPI(controllers=[Reports])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        export = await client.post("/reports/export")
        limited_export = await client.post("/reports/export")
        reports = await client.get("/reports")
        daily = await client.get("/reports/daily")
        query_export = await client.request("QUERY", "/reports/export")

    assert export.status_code == query_export.status_code == 200
    assert reports.status_code == 200
    assert limited_export.status_code == daily.status_code == 429
    assert limited_export.headers["content-type"] == "application/problem+json"
    assert 0 < int(limited_export.headers["retry-after"]) <= 60
    assert limited_export.json()["meta"] == {"limit": 1, "remaining": 0}


async def _set_identity(request: Request) -> None:
    request.state.account_id = request.headers["X-Test-Account"]


def _account_key(request: Request) -> str:
    return str(request.state.account_id)


class Accounts(Controller):
    @get("/balance", rate_limit="1/minute", dependencies=[Depends(_set_identity)])
    async def balance(self) -> int:
        return 42


@pytest.mark.anyio
async def test_controller_uses_configured_strategy_and_key_across_app_instances() -> None:
    storage = MemoryStorage()
    strategy = FixedWindowRateLimiter(storage)
    app = FastAPI(controllers=[Accounts], rate_limit_strategy=strategy, rate_limit_key=_account_key)
    other_app = FastAPI(
        controllers=[Accounts], rate_limit_strategy=strategy, rate_limit_key=_account_key
    )
    first_transport = httpx.ASGITransport(app=app)
    second_transport = httpx.ASGITransport(app=other_app)
    async with (
        httpx.AsyncClient(transport=first_transport, base_url="http://test") as first,
        httpx.AsyncClient(transport=second_transport, base_url="http://test") as second,
    ):
        account = {"X-Test-Account": "billing"}
        allowed = await first.get("/balance", headers=account)
        rejected = await second.get("/balance", headers=account)
        other_account = await second.get("/balance", headers={"X-Test-Account": "sales"})

    assert (allowed.status_code, allowed.json()) == (200, 42)
    assert rejected.status_code == 429
    assert other_account.status_code == 200
