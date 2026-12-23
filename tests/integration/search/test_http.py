import httpx
import pytest
from litestar.testing import AsyncTestClient

from papilio_api.fastapi import FastAPI
from papilio_api.litestar import Litestar, get
from papilio_api.search import dataclass as dc
from papilio_api.search import msgspec as ms
from papilio_api.search import pydantic as py


@get("/range")
async def bounds() -> ms.RangeOption[int]:
    return ms.RangeOption[int].from_bounds((0, None))


async def option() -> dc.Option[str]:
    return dc.Option(value="x", label="X", count=0)


async def bounds_model() -> py.RangeOption[int]:
    return py.RangeOption[int].from_bounds((0, None))


@pytest.mark.anyio
async def test_search_on_native_http_routes() -> None:
    app = FastAPI()
    app.get("/range")(bounds_model)
    app.get("/option")(option)
    other = Litestar(route_handlers=[bounds, get("/option")(option)])
    transport = httpx.ASGITransport(app=app)
    async with (
        httpx.AsyncClient(transport=transport, base_url="http://test") as fast,
        AsyncTestClient(other) as lite,
    ):
        for client, path in ((fast, "/openapi.json"), (lite, "/schema/openapi.json")):
            response = await client.get("/range")
            assert response.json() == {"type": "range", "from": 0, "to": None}
            choice = await client.get("/option")
            assert choice.json() == {"value": "x", "label": "X", "count": 0}
            schema = await client.get(path)
            assert schema.status_code == 200
            assert b'"from"' in schema.content
            assert b'"from_"' not in schema.content


async def plain_bounds() -> dc.RangeOption[int]:
    return dc.RangeOption[int].from_bounds((0, None))


async def struct_bounds() -> ms.RangeOption[int]:
    return ms.RangeOption[int].from_bounds((0, None))


@pytest.mark.anyio
async def test_fastapi_response_schema_for_structs_and_dataclasses() -> None:
    app = FastAPI()
    app.get("/struct", response_model=py.RangeOption[int])(struct_bounds)
    app.get("/plain", response_model=py.RangeOption[int])(plain_bounds)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for path in ("/struct", "/plain"):
            response = await client.get(path)
            assert response.json() == {"type": "range", "from": 0, "to": None}


@get("/plain")
async def plain_wire() -> dict[str, int | str | None]:
    bounds = dc.RangeOption[int].from_bounds((0, None))
    return bounds.as_dict()


@pytest.mark.anyio
async def test_litestar_pydantic_and_dataclass_aliases() -> None:
    from litestar.plugins.pydantic import PydanticPlugin

    app = Litestar(
        route_handlers=[get("/model")(bounds_model), plain_wire],
        plugins=[PydanticPlugin(prefer_alias=True)],
    )
    async with AsyncTestClient(app) as client:
        for path in ("/model", "/plain"):
            response = await client.get(path)
            assert response.json() == {"type": "range", "from": 0, "to": None}
        schema = await client.get("/schema/openapi.json")
        assert schema.status_code == 200
        assert b'"from"' in schema.content
        assert b'"from_"' not in schema.content
