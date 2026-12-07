from dataclasses import dataclass

import httpx
import pytest

from papilio_api.fastapi import Controller, FastAPI, Router, get, head, options, post, query
from papilio_api.fastapi.responses import Response
from papilio_api.val import pydantic as val


@dataclass
class Report:
    id: val.PositiveInt


class BaseReports(Controller):
    @get("/{report_id}")
    async def read(self, report_id: val.PositiveInt) -> Report:
        raise AssertionError("The subclass overrides and registers this route.")


class Reports(BaseReports):
    path = "/reports"
    tags = ("reports",)

    @get("/{report_id}")
    async def read(self, report_id: val.PositiveInt) -> Report:
        return Report(id=report_id)

    @post("/search", status_code=201)
    @query("/search")
    async def search(self, filters: Report) -> Report:
        return filters


@pytest.mark.anyio
async def test_controller_preserves_native_validation_and_options() -> None:
    app = FastAPI(controllers=[Reports], title="Reporting")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        read = await client.get("/reports/5")
        invalid_path = await client.get("/reports/0")
        found = await client.request("QUERY", "/reports/search", json={"id": 8})
        invalid_body = await client.request("QUERY", "/reports/search", json={"id": 0})
        posted = await client.post("/reports/search", json={"id": 8})

    assert (read.status_code, read.json()) == (200, {"id": 5})
    assert invalid_path.status_code == 422
    assert (found.status_code, found.json()) == (200, {"id": 8})
    assert invalid_body.status_code == 422
    assert posted.status_code == 201

    schema = app.openapi()
    read_operation = schema["paths"]["/reports/{report_id}"]["get"]
    assert schema["info"]["title"] == "Reporting"
    assert read_operation["parameters"][0]["schema"]["exclusiveMinimum"] == 0
    assert read_operation["tags"] == ["reports"]
    assert set(schema["paths"]["/reports/search"]) == {"post"}


@pytest.mark.anyio
async def test_standalone_router_accepts_explicit_query_and_keeps_native_mounting() -> None:
    router = Router(prefix="/reports")

    async def search(filters: Report) -> Report:
        return filters

    router.query("/search")(search)

    app = FastAPI()
    app.include_router(router, prefix="/v1")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.request("QUERY", "/v1/reports/search", json={"id": 1})
        wrong_method = await client.get("/v1/reports/search")

    assert (response.status_code, response.json()) == (200, {"id": 1})
    assert wrong_method.status_code == 405


@pytest.mark.anyio
async def test_controller_declares_head_and_options() -> None:
    class ReportMethods(Controller):
        @head("/reports/{report_id}")
        async def report_head(self, report_id: int) -> Response:
            return Response(headers={"etag": f'"{report_id}"'})

        @options("/reports/{report_id}", status_code=204)
        async def report_options(self) -> Response:
            return Response(status_code=204, headers={"allow": "HEAD, OPTIONS"})

    app = FastAPI(controllers=[ReportMethods])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        metadata = await client.head("/reports/5")
        methods = await client.options("/reports/5")

    assert (metadata.status_code, metadata.headers["etag"], metadata.content) == (200, '"5"', b"")
    assert (methods.status_code, methods.headers["allow"], methods.content) == (
        204,
        "HEAD, OPTIONS",
        b"",
    )
    assert set(app.openapi()["paths"]["/reports/{report_id}"]) == {"head", "options"}
