from dataclasses import dataclass

import httpx
import pytest

from papilio_api.fastapi import Controller, FastAPI, get
from papilio_api.pagination import PagerMeta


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
