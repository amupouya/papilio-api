# Pagination metadata

Use `PagerMeta` when an endpoint has a total item count and needs to report page
counts and navigation. The application supplies the count and selected items,
and its own output model determines the JSON shape.

```python
from papilio_api.pagination import PagerMeta

pager = PagerMeta.from_total(page=2, per_page=20, total=41)
assert pager.total_pages == 3
assert pager.has_prev and pager.has_next
```

Pages start at `1`. `page` and `per_page` must be positive and `total` must be
non-negative. An empty result has zero pages. Navigation flags describe the
existence of the immediately previous and next pages. The endpoint chooses how
to respond when a requested page is past the end.

## Numbered pages in FastAPI

Follow the [FastAPI quickstart](fastapi/README.md#install) to install the
development wheel and Uvicorn. Save this example as `app.py`.

```python
from typing import Annotated, Literal

from papilio_api.fastapi import Controller, FastAPI, get, problem_handlers
from papilio_api.fastapi.inputs import Field, Query, Request
from papilio_api.fastapi.pagination import PageMeta, PageQry, page_result
from papilio_api.responses.pydantic import Page

REPORTS = {"daily": "jobs", "weekly": "api"}


class ReportsQry(PageQry):
    sort: Literal["name", "-name"] = "name"
    tag: list[str] = Field(default_factory=list)


class ReportsController(Controller):
    @get("/reports")
    async def list_reports(
        self, request: Request, query: Annotated[ReportsQry, Query()]
    ) -> Page[str, PageMeta]:
        reports = [name for name, tag in REPORTS.items() if not query.tag or tag in query.tag]
        reports.sort(reverse=query.sort == "-name")
        start = query.offset
        items = reports[start : start + query.per_page]
        return page_result(request.url, query, items=items, total=len(reports))


app = FastAPI(controllers=[ReportsController], exception_handlers=problem_handlers())
```

```bash
python -m uvicorn app:app
```

```bash
curl -sS 'http://127.0.0.1:8000/reports?per_page=1&sort=-name&tag=api&tag=jobs'
```

The route returns HTTP 200. Follow `meta.links.next` to fetch the second page.
FastAPI includes the query fields and response metadata in OpenAPI.

```json
{
  "data": ["weekly"],
  "meta": {
    "pager": {"total_items": 2, "total_pages": 2, "has_prev": false, "has_next": true},
    "links": {
      "prev": null,
      "next": "http://127.0.0.1:8000/reports?per_page=1&sort=-name&tag=api&tag=jobs&page=2"
    }
  }
}
```

`PageQry` defaults to page `1` and `20` items per page, with a maximum of
`100` items per page. Override the field on your query model to change its
default or bound. Add filters and allowed sort values using ordinary typed
fields. The application applies those filters and selects the items and total
from its own data source. `page_result()` wraps the items and builds links
that update `page` and preserve other query values, including repeated filters.
Missing adjacent pages have `null` links.

For a custom response, call `page_meta(request.url, query, total=total)` and
use its `pager` and `links` in your own [typed response model](responses.md).
Use `page_links()` separately when you already have a `PagerMeta`.

## Encrypted cursor links in FastAPI

Build the development wheel as in the [FastAPI quickstart](fastapi/README.md#install).
Install the cursor extra and generate a key for the example.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[fastapi-cursor]' uvicorn
export PAPILIO_CURSOR_KEY="$(python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
```

Save this example as `app.py`. It uses a dictionary as the data source.

```python
import os
from typing import Annotated

from papilio_api.fastapi import Depends, FastAPI
from papilio_api.fastapi.inputs import Query, Request
from papilio_api.fastapi.pagination.cursor import (
    CursorPageMeta,
    CursorPager,
    CursorPosition,
    CursorQry,
)
from papilio_api.responses.pydantic import Page

REPORT_FEED = {
    None: (["daily"], "weekly", None),
    CursorPosition("weekly", "next"): (["weekly"], None, "daily"),
    CursorPosition("daily", "prev"): (["daily"], "weekly", None),
}
report_cursors = CursorPager(key=os.environ["PAPILIO_CURSOR_KEY"], scope="reports", ttl=900)


async def get_report_cursors() -> CursorPager:
    return report_cursors


ReportCursors = Annotated[CursorPager, Depends(get_report_cursors)]
app = FastAPI()


@app.get("/report-feed")
async def report_feed(
    request: Request, query: Annotated[CursorQry, Query()], cursors: ReportCursors
) -> Page[str, CursorPageMeta]:
    position = cursors.read(query.cursor, url=request.url)
    items, next_position, prev_position = REPORT_FEED[position]
    return cursors.result(
        request.url, items=items, next_position=next_position, prev_position=prev_position
    )
```

```bash
python -m uvicorn app:app
```

```bash
curl -sS 'http://127.0.0.1:8000/report-feed?per_page=1'
```

The first response returns `daily` with a `meta.links.next` URL and a `null`
previous link. Follow that URL to get `weekly`. The last page has a previous
link and a `null` next link.

Use a stable key from application settings across workers. `ttl` is in seconds.
The token carries the position and direction. It is valid for the configured
scope, request path, and query values that accompanied it. Follow the generated
URL as returned. Start with a fresh request to change filters, sort order, or
page size. Invalid or expired cursors return HTTP 400.

In a real module, replace `REPORT_FEED` with a service that uses `query.per_page`,
applies the requested filters and ordering, and returns the positions of
available adjacent pages. The service applies its usual access rules to every
request. `CursorQry` can be subclassed to add native typed filters.

## Application-provided cursor tokens

Use `Page[T, CursorMeta]` when the data source supplies tokens for adjacent
pages. Add this route to the same `app.py` to see how the client passes a
token back. In this example a dictionary stands in for the data source.

```python
from papilio_api.errors import BadRequestError
from papilio_api.pagination import CursorMeta

REPORT_FEED = {
    None: (["daily"], CursorMeta(next_cursor="weekly+next")),
    "weekly+next": (["weekly"], CursorMeta(prev_cursor="daily+prev")),
    "daily+prev": (["daily"], CursorMeta(next_cursor="weekly+next")),
}


@app.get("/report-feed")
async def report_feed(cursor: str | None = None) -> Page[str, CursorMeta]:
    page = REPORT_FEED.get(cursor)
    if page is None:
        raise BadRequestError("Invalid cursor.")
    items, meta = page
    return Page(data=items, meta=meta)
```

```bash
curl -sS 'http://127.0.0.1:8000/report-feed'
curl -sSG 'http://127.0.0.1:8000/report-feed' --data-urlencode 'cursor=weekly+next'
```

The first request returns `daily` with `next_cursor` set to `weekly+next`.
The second returns `weekly` with `next_cursor` set to `null` and
`prev_cursor` set to `daily+prev`. Your data source defines the ordering,
interprets the tokens, and returns `None` for a missing neighbour. You can
make a URL from a token with `request.url.include_query_params(cursor=token)`.
