import pytest
from litestar.testing import AsyncTestClient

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
async def test_litestar_search_options_and_schema() -> None:
    app = Litestar(route_handlers=[bounds, get("/option")(option)])
    async with AsyncTestClient(app) as client:
        response = await client.get("/range")
        assert response.json() == {"type": "range", "from": 0, "to": None}
        choice = await client.get("/option")
        assert choice.json() == {"value": "x", "label": "X", "count": 0}
        schema = await client.get("/schema/openapi.json")
        assert schema.status_code == 200
        assert b'"from"' in schema.content
        assert b'"from_"' not in schema.content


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
