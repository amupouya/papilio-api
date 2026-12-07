# HTTP tools in Litestar

## Conditional reads and writes

Call `conditional_read()` before rendering a read response. The application
supplies the ETag for the representation it is about to return. Litestar
provides its own `Response` and `ETag` types.

```python
from papilio_api.litestar import get
from papilio_api.litestar.conditional import conditional_read
from papilio_api.litestar.inputs import Request
from papilio_api.litestar.responses import Response


@get("/report")
async def report(request: Request) -> Response[dict[str, int]] | Response[None]:
    etag = '"report-1"'
    cached = conditional_read(request, etag)
    if cached is not None:
        return cached
    return Response({"id": 1}, headers={"ETag": etag})
```

A read with `If-None-Match: "report-1"` returns `304`. In an edit handler,
call `require_match(request, etag, required=True)` before the atomic version
check and update in the service. A supplied stale condition returns `412`.
With `required=True`, a missing condition returns `428`.

## Versioned routes and response headers

Use `Router(path="/v1", route_handlers=[...])` at startup to group a version.
A controller may define `response_headers` for its routes. Add lifecycle dates
as native response headers and mark selected HTTP handlers with `deprecated=True`.

```python
from datetime import UTC, datetime

from papilio_api.litestar import Router
from papilio_api.litestar.lifecycle import deprecation_headers

legacy = deprecation_headers(
    since=datetime(2027, 1, 1, tzinfo=UTC),
    sunset=datetime(2027, 4, 1, tzinfo=UTC),
    migration_url="/guides/reports-v2",
)
v1 = Router(path="/v1", route_handlers=[ReportsV1], response_headers=legacy)
```

`deprecated=True` is the handler's native OpenAPI flag. The router supplies
headers to the responses of the routes it owns. The app controls retirement
through normal deployment.

For a `201 Created` response, give the detail route a native name and use
`request.url_for("reports:detail", report_id=report.id)` as the response's
`Location` header. The URL uses the prefixes registered on the application.

## Uploads and streaming

Use `MultipartBody[Model]` with an `UploadFile` field for uploads. Pass the file
to `iter_upload(file, chunk_size=...)` to read bounded chunks from its current
position. For downloads, return the native `File` or `Stream` from
`papilio_api.litestar.responses`. The same module exposes `Redirect`,
`ServerSentEvent`, and `ServerSentEventMessage`.

Set `request_max_body_size` on the app or the upload route to cap incoming
request size before reading the file.
