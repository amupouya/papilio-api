from dataclasses import dataclass

import httpx
import pytest
from pydantic import BaseModel

from papilio_api.errors import NotFoundError
from papilio_api.fastapi import Controller, FastAPI, get, problem_handlers
from papilio_api.pagination import PagerMeta
from papilio_api.responses.pydantic import Page, Result, ResultMeta


class ReportOut(BaseModel):
    id: int


@dataclass
class ReportMeta:
    locale: str


@dataclass
class ReportsMeta:
    pager: PagerMeta
    sorts: list[str]


ReportResult = Result[ReportOut]
LatestReport = ResultMeta[ReportOut, ReportMeta]
ReportsPage = Page[ReportOut, ReportsMeta]


class ReportsController(Controller):
    @get("/reports/latest")
    async def latest(self) -> LatestReport:
        report = ReportOut(id=1)
        meta = ReportMeta(locale="fa")
        return LatestReport(data=report, meta=meta)

    @get("/reports/{report_id}")
    async def read(self, report_id: int) -> ReportResult:
        if report_id != 1:
            raise NotFoundError("Report was not found.", code="report_not_found")
        report = ReportOut(id=report_id)
        return ReportResult(data=report)

    @get("/reports")
    async def list_reports(self) -> ReportsPage:
        pager = PagerMeta.from_total(page=1, per_page=20, total=1)
        meta = ReportsMeta(pager=pager, sorts=["id"])
        report = ReportOut(id=1)
        return ReportsPage(data=[report], meta=meta)


@pytest.mark.anyio
async def test_responses_preserve_typed_data_and_custom_meta() -> None:
    app = FastAPI(controllers=[ReportsController])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        result = await client.get("/reports/1")
        latest = await client.get("/reports/latest")
        page = await client.get("/reports")

    assert (result.status_code, result.json()) == (200, {"data": {"id": 1}})
    assert (latest.status_code, latest.json()) == (
        200,
        {"data": {"id": 1}, "meta": {"locale": "fa"}},
    )
    assert page.status_code == 200
    assert page.json() == {
        "data": [{"id": 1}],
        "meta": {
            "pager": {"total_items": 1, "total_pages": 1, "has_prev": False, "has_next": False},
            "sorts": ["id"],
        },
    }

    schema = app.openapi()
    path = schema["paths"]["/reports"]["get"]
    ref = path["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    models = schema["components"]["schemas"]
    page_schema = models[ref.rsplit("/", 1)[-1]]
    assert set(page_schema["required"]) == {"data", "meta"}
    props = page_schema["properties"]
    assert props["data"]["type"] == "array"
    assert props["data"]["items"]["$ref"] == "#/components/schemas/ReportOut"
    assert props["meta"]["$ref"] == "#/components/schemas/ReportsMeta"

    latest_path = schema["paths"]["/reports/latest"]["get"]
    latest_ref = latest_path["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    latest_schema = models[latest_ref.rsplit("/", 1)[-1]]
    assert set(latest_schema["required"]) == {"data", "meta"}
    assert latest_schema["properties"]["data"]["$ref"] == "#/components/schemas/ReportOut"
    assert latest_schema["properties"]["meta"]["$ref"] == "#/components/schemas/ReportMeta"


@pytest.mark.anyio
async def test_error_from_a_result_route_keeps_problem_details() -> None:
    handlers = problem_handlers()
    app = FastAPI(controllers=[ReportsController], exception_handlers=handlers)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        error = await client.get("/reports/42")

    assert error.status_code == 404
    assert error.headers["content-type"] == "application/problem+json"
    assert error.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "Report was not found.",
        "code": "report_not_found",
    }
