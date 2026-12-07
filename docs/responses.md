# JSON responses

Use `Result[T]` for a response with `data`. Use `Page[T, M]` for a list of
items with `data` and typed `meta`. The route's return annotation describes
the shape to FastAPI. Use a standard-library dataclass or a Pydantic model
for your output types.

## Return an item or a page

Follow the [FastAPI quickstart](fastapi/README.md#install) to install the
development wheel and Uvicorn. Save this example as `app.py`.

```python
from dataclasses import dataclass

from papilio_api.errors import NotFound
from papilio_api.fastapi import Controller, FastAPI, get, problem_handlers
from papilio_api.pagination import PagerMeta
from papilio_api.responses import Page, Result


@dataclass
class ReportOut:
    id: int


@dataclass
class ReportsMeta:
    pager: PagerMeta
    sorts: list[str]


class ReportsController(Controller):
    @get("/reports/{report_id}")
    async def read(self, report_id: int) -> Result[ReportOut]:
        if report_id != 1:
            raise NotFound("Report was not found.", code="report_not_found")
        report = ReportOut(id=report_id)
        return Result(data=report)

    @get("/reports")
    async def list_reports(self) -> Page[ReportOut, ReportsMeta]:
        pager = PagerMeta.from_total(page=1, per_page=20, total=1)
        meta = ReportsMeta(pager=pager, sorts=["id"])
        report = ReportOut(id=1)
        return Page(data=[report], meta=meta)


handlers = problem_handlers()
app = FastAPI(controllers=[ReportsController], exception_handlers=handlers)
```

```bash
python -m uvicorn app:app
```

```bash
curl -sS http://127.0.0.1:8000/reports/1
curl -sS http://127.0.0.1:8000/reports
curl -i http://127.0.0.1:8000/reports/42
```

`GET /reports/1` returns `{"data":{"id":1}}`. `GET /reports` returns a typed
page containing the module's custom metadata.

```json
{
  "data": [{"id": 1}],
  "meta": {
    "pager": {"total_items": 1, "total_pages": 1, "has_prev": false, "has_next": false},
    "sorts": ["id"]
  }
}
```

Use `Page[ReportOut, PagerMeta]` when you can put the pager directly under
`meta`. A route returning one item with custom metadata can define its own
native output DTO with `data: ReportOut` and an explicitly typed `meta` field.

## Return an error

`GET /reports/42` returns HTTP 404 with `Content-Type: application/problem+json`
and the stable `report_not_found` error code. Use the same
[HTTP errors](errors.md) with routes that return `Result` or `Page` on success.
`InvalidInput` carries an `errors` list of public field validation issues when
an endpoint needs to report several issues together.
