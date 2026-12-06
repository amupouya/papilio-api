import httpx
import pytest

from papilio_api.fastapi import (
    BaseIn,
    BaseQry,
    Controller,
    FastAPI,
    Field,
    FilterQuery,
    Query,
    get,
    post,
)
from papilio_api.val import pydantic as val


class ReportIn(BaseIn):
    id: val.Id


class ReportsQry(BaseQry):
    ids: val.Ids
    per_page: val.PerPage = 20


class StrictQry(BaseQry, extra="forbid"):
    team: str = Field(alias="team-name")


class ProductsQry(BaseQry):
    page: int = 1
    ids: list[val.Id] = []
    filters: dict[str, str | list[str]] = FilterQuery(alias="filter")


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


class Products(Controller):
    @get("/products")
    async def products(self, params: ProductsQry = Query()) -> ProductsQry:
        return params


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


@pytest.mark.anyio
async def test_filter_query_decodes_brackets_inside_the_query_model() -> None:
    app = FastAPI(controllers=[Products])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/products",
            params=[
                ("page", "2"),
                ("ids", "1"),
                ("ids", "3"),
                ("filter[color][]", "blue"),
                ("filter[color][]", "black"),
                ("filter[size]", "42"),
                ("filter[finish]", "red+blue%26"),
                ("unused[attribute]", "ignored"),
            ],
        )
        empty = await client.get("/products")
        invalid = await client.get("/products", params={"filter[color][nested]": "blue"})

    assert response.status_code == 200
    assert response.json() == {
        "page": 2,
        "ids": [1, 3],
        "filters": {"color": ["blue", "black"], "size": "42", "finish": "red+blue%26"},
    }
    assert (empty.status_code, empty.json()) == (200, {"page": 1, "ids": [], "filters": {}})
    assert invalid.status_code == 422
    assert invalid.json()["detail"][0]["loc"][:3] == ["query", "filter", "color"]
