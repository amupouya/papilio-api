import httpx
import pytest

from papilio_api.fastapi import BaseIn, BaseQry, Controller, FastAPI, Field, Query, get, post
from papilio_api.fastapi.inputs import ConfigDict
from papilio_api.val import pydantic as val


class ReportIn(BaseIn):
    id: val.Id


class ReportsQry(BaseQry):
    ids: val.Ids
    per_page: val.PerPage = 20


class StrictQry(BaseQry):
    model_config = ConfigDict(extra="forbid")

    team: str = Field(alias="team-name")


class Reports(Controller):
    @get("/reports")
    async def reports(self, params: ReportsQry = Query()) -> ReportsQry:
        return params

    @get("/strict")
    async def strict(self, params: StrictQry = Query()) -> StrictQry:
        return params

    @post("/reports")
    async def create(self, data: ReportIn) -> ReportIn:
        return data


@pytest.mark.anyio
async def test_native_query_preserves_repeated_values_and_validates_the_model() -> None:
    app = FastAPI(controllers=[Reports])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/reports",
            params=[("ids", "1"), ("ids", "2"), ("per_page", "25"), ("unused", "1")],
        )
        invalid = await client.get("/reports", params=[("ids", "0")])

    assert (response.status_code, response.json()) == (200, {"ids": [1, 2], "per_page": 25})
    assert invalid.status_code == 422
    assert invalid.json()["detail"][0]["loc"] == ["query", "ids", 0]

    fields = app.openapi()["paths"]["/reports"]["get"]["parameters"]
    assert {field["name"] for field in fields} == {"ids", "per_page"}


@pytest.mark.anyio
async def test_native_inputs_keep_explicit_aliases_and_the_model_extra_policy() -> None:
    app = FastAPI(controllers=[Reports])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        named = await client.get("/strict", params={"team-name": "sales"})
        extra = await client.get("/strict", params={"team-name": "sales", "unused": "1"})
        body = await client.post("/reports", json={"id": 5, "unused": True})

    assert (named.status_code, named.json()) == (200, {"team-name": "sales"})
    assert extra.status_code == 422
    assert extra.json()["detail"][0]["loc"] == ["query", "unused"]
    assert (body.status_code, body.json()) == (200, {"id": 5})
