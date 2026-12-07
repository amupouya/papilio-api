from typing import Annotated, Literal

import pytest
from litestar.testing import AsyncTestClient

from papilio_api.litestar import Litestar, get
from papilio_api.litestar.inputs import QueryParameter
from papilio_api.litestar.pagination import ClassicPagination, PageNumber, PerPage


@get("/reports")
async def reports(
    status: Annotated[
        Literal["open", "closed"] | None, QueryParameter(name="filter[status]")
    ] = None,
    tags: Annotated[list[str] | None, QueryParameter(name="filter[tag]")] = None,
    sort: Annotated[Literal["id", "-id"], QueryParameter()] = "id",
    page: PageNumber = 1,
    per_page: PerPage = 20,
) -> ClassicPagination[str]:
    items = [status or "all", sort, *(tags or [])]
    return ClassicPagination(items=items, page_size=per_page, current_page=page, total_pages=1)


@pytest.mark.anyio
async def test_native_list_parameters_preserve_aliases_repeats_and_bounds() -> None:
    app = Litestar(route_handlers=[reports])
    async with AsyncTestClient(app=app) as client:
        response = await client.get(
            "/reports?filter[status]=open&filter[tag]=api&filter[tag]=jobs&sort=-id&page=1&per_page=5"
        )
        invalid = await client.get("/reports?sort=unknown")
        too_large = await client.get("/reports?per_page=101")

    assert (response.status_code, response.json()) == (
        200,
        {
            "items": ["open", "-id", "api", "jobs"],
            "page_size": 5,
            "current_page": 1,
            "total_pages": 1,
        },
    )
    assert invalid.status_code == too_large.status_code == 400
    parameters = app.openapi_schema.to_schema()["paths"]["/reports"]["get"]["parameters"]
    assert {parameter["name"] for parameter in parameters} >= {
        "filter[status]",
        "filter[tag]",
        "sort",
    }
