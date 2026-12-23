import httpx
import pytest

from papilio_api.fastapi import FastAPI
from papilio_api.search import dataclass as dc
from papilio_api.search import msgspec as ms
from papilio_api.search import pydantic as py


async def option() -> dc.Option[str]:
    return dc.Option(value="x", label="X", count=0)


async def bounds_model() -> py.RangeOption[int]:
    return py.RangeOption[int].from_bounds((0, None))


@pytest.mark.anyio
async def test_fastapi_search_options_and_schema() -> None:
    app = FastAPI()
    app.get("/range")(bounds_model)
    app.get("/option")(option)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/range")
        assert response.json() == {"type": "range", "from": 0, "to": None}
        choice = await client.get("/option")
        assert choice.json() == {"value": "x", "label": "X", "count": 0}
        schema = await client.get("/openapi.json")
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
