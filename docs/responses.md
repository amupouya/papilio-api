# JSON responses

Choose a response type in the route's return annotation. FastAPI uses that
type to render JSON and generate OpenAPI. Data and metadata can use native
dataclasses or Pydantic models.

| Type | JSON fields | Use |
| --- | --- | --- |
| `Result[T]` | `data` | A value or collection. |
| `ResultMeta[T, M]` | `data`, `meta` | A value or collection with your own typed metadata. |
| `Page[T, M]` | `data`, `meta` | A list of items with typed pagination metadata. |
| `Error` | `type`, `title`, `status`, `detail`, and optional extensions | A public HTTP error handled by `problem_handlers()`. |

## Return an item or a page

Follow the [FastAPI quickstart](fastapi/README.md#install) to install the
development wheel and Uvicorn. Save this example as `app.py`.

```python
from dataclasses import dataclass

from papilio_api.errors import NotFound
from papilio_api.fastapi import Controller, FastAPI, get, problem_handlers
from papilio_api.pagination import PagerMeta
from papilio_api.responses import Page, Result, ResultMeta


@dataclass
class ReportOut:
    id: int


@dataclass
class ReportMeta:
    locale: str


@dataclass
class ReportsMeta:
    pager: PagerMeta
    sorts: list[str]


class ReportsController(Controller):
    @get("/reports/latest")
    async def latest(self) -> ResultMeta[ReportOut, ReportMeta]:
        report = ReportOut(id=1)
        meta = ReportMeta(locale="fa")
        return ResultMeta(data=report, meta=meta)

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
curl -sS http://127.0.0.1:8000/reports/latest
curl -sS http://127.0.0.1:8000/reports
curl -i http://127.0.0.1:8000/reports/42
```

- `GET /reports/1` returns `{"data":{"id":1}}`.
- `GET /reports/latest` returns `{"data":{"id":1},"meta":{"locale":"fa"}}`.
- `GET /reports` returns a page containing the module's custom metadata.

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
`meta`.

## Return an error

`GET /reports/42` returns HTTP 404 with `Content-Type: application/problem+json`
and the stable `report_not_found` error code. The body has the `Error` shape
from `papilio_api.responses`. Raise the same [HTTP errors](errors.md) from any
route, including routes that return `ResultMeta` on success.
`InvalidInput` carries an `errors` list of public field validation issues when
an endpoint needs to report several issues together.
