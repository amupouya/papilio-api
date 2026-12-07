# Conditional requests

Use the [FastAPI quickstart](README.md#install) to install the development
wheel and Uvicorn. Select an ETag for the current representation in your
service and apply the helpers on the routes that use it. Pass a quoted
entity-tag such as `"report-1"` to both helpers.

Save this example as `app.py`. It keeps one report in memory in one process.

```python
from dataclasses import dataclass

from papilio_api.fastapi import FastAPI
from papilio_api.fastapi.conditional import ConditionalRead, IfMatch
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
async def read_report(cache: ConditionalRead) -> Report | Response:
    cached = cache(record.etag, cache_control="private, max-age=0")
    if cached is not None:
        return cached
    return Report(title=record.title)


@app.patch("/report")
async def edit_report(report: Report, match: IfMatch, response: Response) -> Report:
    match.require(record.etag, required=True)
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

- `ConditionalRead` sets the ETag and an optional cache policy on the
  response. Call it before building the body. A matching GET or HEAD returns
  an empty `304` with the response headers. Omit `cache_control` to keep the
  policy already set by the route or a dependency.
- `IfMatch.require()` uses strong ETag comparison. Pass `required=True` to
  return `428` when the header is missing. The default allows an ordinary
  write when the client omits the header. `If-Match: *` checks that the
  representation exists, so use a specific strong ETag to guard a revision.

Routes that already work with `Request` or `Response` can call
`conditional_read()` and `require_match()` directly. For a custom response,
`not_modified()` exposes the weak ETag comparison on its own.

For durable data, check the current version and apply the update in one
atomic operation in the service. Derive the new ETag from the version that
was actually stored. If two requests try to update the same version, only
one should succeed.
