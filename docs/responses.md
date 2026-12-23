# JSON responses

Choose the response module for the serializer in your application. Each
module exposes `Result`, `PartialResult`, `ResultMeta`, `Page`, and `Error`.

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
| `PartialResult[T]` | `success: true`, `data`, `errors` | Completed results and failures from independent items. |
| `ResultMeta[T, M]` | `success: true`, `data`, `meta` | A value or collection with your own typed metadata. |
| `Page[T, M]` | `success: true`, `data`, `meta` | A list of items with typed pagination metadata. |
| `Failure` | `success: false`, `error` | A failed request handled by `error_handlers()`. |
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

## Return a partial result

Use `PartialResult` when some items completed and others failed independently.
Use `Result` when all items succeed. If the operation fails as a whole,
including an atomic batch that rolls back, raise an HTTP error instead.

```python
from papilio_api.responses import ItemError
from papilio_api.responses.pydantic import PartialResult

failed = ItemError(("body", "items", 1), "item_not_found", "Item 18 was not found.")
result = PartialResult(data=[42], errors=[failed])
```

```json
{
  "success": true,
  "data": [42],
  "errors": [
    {"location": ["body", "items", 1], "code": "item_not_found", "detail": "Item 18 was not found."}
  ]
}
```

`ItemError.location` identifies the original item so callers can reconcile
failures even when successful results contain only the completed items.

## Return an error

`GET /reports/42` returns HTTP 404 with `Content-Type: application/problem+json`
and the stable `report_not_found` error code. The FastAPI handler renders the
Pydantic `Error` model. Raise the same [HTTP errors](errors.md) from any route,
including routes that return `ResultMeta` on success.
`InvalidInputError` carries an `errors` list of public field validation issues when
an endpoint needs to report several issues together.

To put those details under a single `error` property instead, see the
[JSON error envelope](errors.md#use-the-json-error-envelope).

## Indexed batch errors

An item failure can carry just a stable code and the path in the request.
The application decides whether the batch succeeded partially or failed.

```python
from papilio_api.errors import InvalidInputError
from papilio_api.responses import ItemError
from papilio_api.responses.pydantic import PartialResult

issue = ItemError(("body", "items", 1), code="invalid_value")
partial = PartialResult(data=[42], errors=[issue])
failed = InvalidInputError.from_items([issue], code="no_items_accepted")
```

Use `item_errors(errors, "body", "items", suffix=("value",))` from
`papilio_api.responses` with errors carrying a class-level string `code` and an
integer or absent (`None`) `index`. An unindexed issue points at the collection.
For keyed inputs, build an `ItemError` with the original key in the path.

Pydantic partial results and validation issues omit missing display text.
Plain dataclass and msgspec partial results encode a missing detail as null.
A caller can still supply explicit public text.
