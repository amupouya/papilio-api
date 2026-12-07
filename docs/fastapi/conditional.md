# Conditional requests

Use the [FastAPI quickstart](README.md#install) to install the development
wheel and Uvicorn. Select an ETag for the current representation in your
service and apply the helpers on the routes that use it. Pass a quoted
entity-tag such as `"report-1"` to both helpers.

Save this example as `app.py`. It keeps one report in memory in one process.

```python
from dataclasses import dataclass

from papilio_api.fastapi import FastAPI
from papilio_api.fastapi.conditional import not_modified, require_match
from papilio_api.fastapi.inputs import Request
from papilio_api.fastapi.responses import Response


@dataclass
class Report:
    title: str


@dataclass
class StoredReport:
    title: str = "Daily"
    version: int = 1

    @property
    def etag(self) -> str:
        return f'"report-{self.version}"'


app = FastAPI()
record = StoredReport()


@app.get("/report", response_model=Report, responses={304: {"description": "Not modified"}})
async def read_report(request: Request, response: Response) -> Report | Response:
    etag = record.etag
    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = "private, max-age=0"
    if not_modified(request, etag):
        return Response(status_code=304, headers=response.headers)
    return Report(title=record.title)


@app.patch("/report")
async def edit_report(report: Report, request: Request, response: Response) -> Report:
    require_match(request, record.etag, required=True)
    record.title = report.title
    record.version += 1
    response.headers["ETag"] = record.etag
    return Report(title=record.title)
```

```bash
python -m uvicorn app:app
```

```bash
curl -i http://127.0.0.1:8000/report
curl -i -H 'If-None-Match: "report-1"' http://127.0.0.1:8000/report
curl -i -X PATCH http://127.0.0.1:8000/report \
  -H 'If-Match: "report-1"' -H 'Content-Type: application/json' -d '{"title":"Weekly"}'
curl -i -X PATCH http://127.0.0.1:8000/report \
  -H 'If-Match: "report-1"' -H 'Content-Type: application/json' -d '{"title":"Monthly"}'
```

The first request returns `200` with `ETag: "report-1"`. The second returns
an empty `304` with the same ETag and cache policy. The third updates the
report and returns `ETag: "report-2"`. The fourth returns `412` and the title
stays `Weekly`.

- `not_modified()` uses weak ETag comparison for GET and HEAD. Call it before
  building the body and include the relevant cache headers in the `304`.
- `require_match()` uses strong ETag comparison. Pass `required=True` to
  return `428` when the header is missing. The default allows an ordinary
  write when the client omits the header. `If-Match: *` checks that the
  representation exists, so use a specific strong ETag to guard a revision.

For durable data, check the current version and apply the update in one
atomic operation in the service. Derive the new ETag from the version that
was actually stored. If two requests try to update the same version, only
one should succeed.
