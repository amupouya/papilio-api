# JSON responses

Choose the response module for the serializer in your application. Each
module exposes `Result`, `ResultMeta`, `Page`, and `Error`.

| Import path | Model type | Installation |
| --- | --- | --- |
| `papilio_api.responses.dataclass` | Standard-library dataclasses | Base package |
| `papilio_api.responses.pydantic` | Pydantic models | `pydantic` or `fastapi` extra |
| `papilio_api.responses.msgspec` | msgspec structs | `msgspec` extra |

The examples below select Pydantic for FastAPI's native JSON and OpenAPI
handling. The data and metadata fields accept dataclasses or Pydantic models.
In msgspec applications, encode the selected response directly with `msgspec.json.encode()`.

| Type | JSON fields | Use |
| --- | --- | --- |
| `Result[T]` | `success: true`, `data` | A value or collection. |
| `ResultMeta[T, M]` | `success: true`, `data`, `meta` | A value or collection with your own typed metadata. |
| `Page[T, M]` | `success: true`, `data`, `meta` | A list of items with typed pagination metadata. |
| `Error` | `success: false`, `type`, `title`, `status`, `detail`, and optional extensions | A public HTTP error handled by `problem_handlers()`. |

The flag describes the response envelope. It does not replace the HTTP
status code or imply that accepted background work has finished. Native
responses such as streams and HTTP 204 are not wrapped.

## Return an item or a page

Follow the [FastAPI quickstart](fastapi/README.md#install) to install the
FastAPI extra and Uvicorn. Save this example as `app.py`.

```python
from dataclasses import dataclass

from papilio_api.errors import NotFoundError
from papilio_api.fastapi import Controller, FastAPI, get, problem_handlers
from papilio_api.pagination import PagerMeta
from papilio_api.responses.pydantic import Page, Result, ResultMeta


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


ReportResult = Result[ReportOut]
LatestReport = ResultMeta[ReportOut, ReportMeta]
ReportsPage = Page[ReportOut, ReportsMeta]


class ReportsController(Controller):
    @get("/reports/latest")
    async def latest(self) -> LatestReport:
        report = ReportOut(id=1)
        meta = ReportMeta(locale="fa")
        return LatestReport(data=report, meta=meta)

    @get("/reports/{report_id}")
    async def read(self, report_id: int) -> ReportResult:
        if report_id != 1:
            raise NotFoundError("Report was not found.", code="report_not_found")
        report = ReportOut(id=report_id)
        return ReportResult(data=report)

    @get("/reports")
    async def list_reports(self) -> ReportsPage:
        pager = PagerMeta.from_total(page=1, per_page=20, total=1)
        meta = ReportsMeta(pager=pager, sorts=["id"])
        report = ReportOut(id=1)
        return ReportsPage(data=[report], meta=meta)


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

- `GET /reports/1` returns `{"success":true,"data":{"id":1}}`.
- `GET /reports/latest` returns `{"success":true,"data":{"id":1},"meta":{"locale":"fa"}}`.
- `GET /reports` returns a page containing the module's custom metadata.

```json
{
  "success": true,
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
and the stable `report_not_found` error code. The FastAPI handler renders the
Pydantic `Error` model. Raise the same [HTTP errors](errors.md) from any route,
including routes that return `ResultMeta` on success.
`InvalidInputError` carries an `errors` list of public field validation issues when
an endpoint needs to report several issues together.
