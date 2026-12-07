from dataclasses import dataclass
from typing import Annotated, Literal

import httpx
import pytest

from papilio_api.fastapi import Controller, FastAPI, get
from papilio_api.fastapi.inputs import Field, Query, Request
from papilio_api.fastapi.pagination import PageLinks, PageQry, page_links
from papilio_api.pagination import CursorMeta, PagerMeta
from papilio_api.responses.pydantic import Page


@dataclass
class ReportsOut:
    reports: list[str]
    pager: PagerMeta


class ReportsController(Controller):
    @get("/reports")
    async def reports(self) -> ReportsOut:
        pager = PagerMeta.from_total(page=1, per_page=1, total=2)
        return ReportsOut(reports=["daily"], pager=pager)


@pytest.mark.anyio
async def test_native_response_can_include_pagination_metadata() -> None:
    app = FastAPI(controllers=[ReportsController])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/reports")

    assert response.status_code == 200
    assert response.json() == {
        "reports": ["daily"],
        "pager": {"total_items": 2, "total_pages": 2, "has_prev": False, "has_next": True},
    }
    schemas = app.openapi()["components"]["schemas"]
    assert schemas["ReportsOut"]["properties"]["pager"]["$ref"] == "#/components/schemas/PagerMeta"


class ReportListQry(PageQry):
    sort: Literal["name", "-name"] = "name"
    tag: list[str] = Field(default_factory=list)


@dataclass
class ReportListMeta:
    pager: PagerMeta
    links: PageLinks


class ReportList(Controller):
    @get("/reports")
    async def reports(
        self, request: Request, query: Annotated[ReportListQry, Query()]
    ) -> Page[str, ReportListMeta]:
        items = sorted(query.tag, reverse=query.sort == "-name")
        start = (query.page - 1) * query.per_page
        data = items[start : start + query.per_page]
        pager = PagerMeta.from_total(page=query.page, per_page=query.per_page, total=len(items))
        links = page_links(request.url, page=query.page, pager=pager)
        meta = ReportListMeta(pager=pager, links=links)
        return Page(data=data, meta=meta)


@pytest.mark.anyio
async def test_page_query_and_links_keep_sort_and_repeated_filters() -> None:
    app = FastAPI(controllers=[ReportList])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.get("/reports?per_page=1&tag=api&tag=jobs&sort=-name&unused=1")
        assert first.status_code == 200
        assert first.json()["data"] == ["jobs"]
        first_links = first.json()["meta"]["links"]
        assert first_links == {
            "prev": None,
            "next": "http://test/reports?per_page=1&tag=api&tag=jobs&sort=-name&unused=1&page=2",
        }

        last = await client.get(first_links["next"])
        empty = await client.get("/reports")
        invalid = await client.get("/reports?page=0&per_page=101&sort=unknown")

    assert last.status_code == 200
    assert last.json()["data"] == ["api"]
    assert last.json()["meta"]["links"] == {
        "prev": "http://test/reports?per_page=1&tag=api&tag=jobs&sort=-name&unused=1&page=1",
        "next": None,
    }
    assert empty.status_code == 200
    assert empty.json()["meta"]["links"] == {"prev": None, "next": None}
    assert invalid.status_code == 422
    assert {issue["loc"][-1] for issue in invalid.json()["detail"]} == {"page", "per_page", "sort"}

    parameters = app.openapi()["paths"]["/reports"]["get"]["parameters"]
    assert {parameter["name"] for parameter in parameters} == {"page", "per_page", "sort", "tag"}


@pytest.mark.anyio
async def test_cursor_tokens_round_trip_through_a_native_page_response() -> None:
    app = FastAPI()

    @app.get("/reports")
    async def report_feed(cursor: str | None = None) -> Page[str, CursorMeta]:
        if cursor == "weekly+next":
            return Page(data=["weekly"], meta=CursorMeta(prev_cursor="daily+prev"))
        return Page(data=["daily"], meta=CursorMeta(next_cursor="weekly+next"))

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.get("/reports")
        assert first.status_code == 200
        assert first.json() == {
            "data": ["daily"],
            "meta": {"next_cursor": "weekly+next", "prev_cursor": None},
        }
        last = await client.get("/reports", params={"cursor": first.json()["meta"]["next_cursor"]})

    assert last.status_code == 200
    assert last.json() == {
        "data": ["weekly"],
        "meta": {"next_cursor": None, "prev_cursor": "daily+prev"},
    }
