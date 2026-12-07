# List requests and pagination in Litestar

Use the native `QueryParameter` marker to name and validate each allowed filter.
Names such as `filter[status]` work directly, including repeated values when the
parameter type is a list. A `Literal` describes the sort values in OpenAPI and
rejects unrecognized choices. The reporting service applies them to its data.

Follow the [Litestar quickstart](README.md#install) to install and run this
example as `app.py`.

```python
from typing import Annotated, Literal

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
    offset = (page - 1) * per_page
    selected = items[offset : offset + per_page]
    total_pages = (len(items) + per_page - 1) // per_page
    return ClassicPagination(
        items=selected, page_size=per_page, current_page=page, total_pages=total_pages
    )


app = Litestar(route_handlers=[reports])
```

```bash
python -m uvicorn app:app
curl -sSG http://127.0.0.1:8000/reports \
  --data-urlencode 'filter[status]=open' --data-urlencode 'filter[tag]=api' \
  --data-urlencode 'filter[tag]=jobs' --data-urlencode 'sort=-id'
```

The example echoes the selected filters and sort to demonstrate parsing. The
response has `items: ["open", "-id", "api", "jobs"]` and `total_pages: 1`.
An invalid sort or a page size above `100` gives HTTP `400`.

Choose `ClassicPagination` or `CursorPagination` for Litestar's native result
shapes. The paginator base classes in the same module
are available when a service needs to implement a native pagination strategy.

## Encrypted next and previous links

Install the `litestar-cursor` extra when the service needs encrypted, expiring
positions. Configure `CursorPager(key=..., scope="reports", ttl=900)` at startup,
using the same key across application workers. A module keeps its own sort
order and determines the adjacent positions.

```python
from papilio_api.litestar import get
from papilio_api.litestar.inputs import Request
from papilio_api.litestar.pagination import PerPage
from papilio_api.litestar.pagination.cursor import CursorPageMeta, CursorQry
from papilio_api.responses.dataclass import Page


@get("/report-feed")
async def report_feed(
    request: Request, cursor: CursorQry = None, per_page: PerPage = 20
) -> Page[str, CursorPageMeta]:
    position = cursors.read(cursor, url=request.url)
    items, following, previous = await report_service.list_page(position, per_page)
    return cursors.result(request.url, items=items, next_position=following, prev_position=previous)
```

Follow the returned `meta.links.next` or `meta.links.prev` URL to navigate.
The pager preserves repeated query values. A token issued for a different
path, scope, or filter set returns `400`, as does an invalid or expired token.
