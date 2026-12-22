import httpx
import pytest

from papilio_api.fastapi import Controller, FastAPI, get, post, query
from papilio_api.fastapi.middleware import MemoryLimit
from papilio_api.ratelimit import rate_limit


class Reports(Controller):
    limits = [rate_limit("4/minute")]
    path = "/reports"

    @get("/{item}")
    @rate_limit("1/minute")
    async def detail(self, item: int) -> int:
        return item

    @post("/export")
    @query("/export")
    @rate_limit("1/minute")
    async def export(self) -> str:
        return "queued"


@pytest.mark.anyio
async def test_group_and_endpoint_use_the_complete_registered_path() -> None:
    app = FastAPI()
    app.add_middleware(MemoryLimit, quota="6/minute")
    app.include_controller(Reports, prefix="/v1")
    app.include_controller(Reports, prefix="/v2")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/v1/reports/1")).status_code == 200
        assert (await client.get("/v1/reports/2")).status_code == 429
        assert (await client.post("/v1/reports/export")).status_code == 200
        assert (await client.request("QUERY", "/v1/reports/export")).status_code == 200
        assert (await client.get("/v2/reports/2")).status_code == 200
        assert (await client.post("/v2/reports/export")).status_code == 200
        assert (await client.request("QUERY", "/v2/reports/export")).status_code == 429


@pytest.mark.anyio
async def test_group_charges_even_when_the_endpoint_later_rejects() -> None:
    class Files(Controller):
        limits = [rate_limit("2/minute")]
        path = "/files"

        @get("/one")
        @rate_limit("1/minute")
        async def first(self) -> str:
            return "one"

        @get("/two")
        async def second(self) -> str:
            return "two"

    app = FastAPI(controllers=[Files])
    app.add_middleware(MemoryLimit)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/files/one")).status_code == 200
        assert (await client.get("/files/one")).status_code == 429
        assert (await client.get("/files/two")).status_code == 429


def test_controller_uses_limits_instead_of_a_class_decorator() -> None:
    limit = rate_limit("1/minute")
    with pytest.raises(TypeError, match="limits"):
        limit(Reports)
