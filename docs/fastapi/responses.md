# FastAPI responses

Follow the [FastAPI quickstart](README.md#install) to install the
FastAPI extra and Uvicorn. Save this example as `app.py`.

```python
from dataclasses import dataclass

from papilio_api.fastapi import Controller, FastAPI, delete, get, post
from papilio_api.fastapi.responses import Location
from papilio_api.responses.pydantic import Result


@dataclass
class ReportOut:
    id: int


ReportResult = Result[ReportOut]


class ReportsController(Controller):
    path = "/reports"

    @get("/{report_id}", name="reports:detail")
    async def detail(self, report_id: int) -> ReportResult:
        return ReportResult(data=ReportOut(id=report_id))

    @post(
        "",
        status_code=201,
        responses={201: {"headers": {"Location": {"schema": {"type": "string"}}}}},
    )
    async def create(self, location: Location) -> ReportResult:
        report = ReportOut(id=42)
        location.to("reports:detail", report_id=report.id)
        return ReportResult(data=report)

    @post("/jobs", status_code=202)
    async def submit(self) -> Result[int]:
        return Result(data=9)

    @delete("/{report_id}", status_code=204)
    async def remove(self, report_id: int) -> None:
        return None


app = FastAPI(controllers=[ReportsController])
```

```bash
python -m uvicorn app:app
```

```bash
curl -i -X POST http://127.0.0.1:8000/reports
curl -i -X POST http://127.0.0.1:8000/reports/jobs
curl -i -X DELETE http://127.0.0.1:8000/reports/42
```

- The first response is `201` with `Location: http://127.0.0.1:8000/reports/42`
  and `{"success":true,"data":{"id":42}}`. `Location.to()` looks up the named route using the
  request and sets the header on FastAPI's response. The `responses` option
  documents the header in OpenAPI.
- The second response is `202` with `{"success":true,"data":9}`. A worker can report the status
  later through a separate endpoint, whose URL can also be set with `Location`.
- The delete response is `204` with an empty body.

Use the [JSON response models](../responses.md) to add typed result data or
metadata. Use `head` and `options` for explicit HEAD and OPTIONS controller
routes, with the same options as `get` and `post`.

## Server-sent events

Add this route to the same `app.py` to yield an event through FastAPI's native
SSE support.

```python
from collections.abc import AsyncIterator

from papilio_api.fastapi.responses import EventSourceResponse, ServerSentEvent


@app.get("/report-events", response_class=EventSourceResponse)
async def report_events() -> AsyncIterator[ServerSentEvent]:
    yield ServerSentEvent(event="report", data={"id": 42})
```

```bash
curl -sN http://127.0.0.1:8000/report-events
```

```text
event: report
data: {"id": 42}

```

`Response`, `FileResponse`, and `StreamingResponse` are available from the same
module. See [file streaming](files.md) for a file and stream example.
