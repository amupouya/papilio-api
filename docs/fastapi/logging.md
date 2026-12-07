# Request logging

Add `RequestLoggingMiddleware` to record when each HTTP request reaches the
application and how long the response takes. Uvicorn continues to emit its
native access log and startup messages.

Follow the [CLI setup](cli.md) to install the development wheel. Save this
app as `app.py`.

```python
from papilio_api.fastapi import FastAPI
from papilio_api.fastapi.middleware import RequestLoggingMiddleware

app = FastAPI()
app.add_middleware(RequestLoggingMiddleware)


@app.get("/reports/{report_id}")
async def report(report_id: int) -> dict[str, int]:
    return {"id": report_id}
```

```bash
papilio-fastapi run --entrypoint app:app
```

Send a request from another terminal.

```bash
curl -sS http://127.0.0.1:8000/reports/1
```

Expect `{"id":1}` and both the Uvicorn access line and a `Papilio` timing
line. The Papilio record includes the route template, status, UTC timestamps,
elapsed milliseconds, and a request ID. Add [request ID middleware](request-id.md)
to share the ID with the app and client. The timing record uses standard logging
and defaults to `uvicorn.papilio.access`, which inherits Uvicorn's formatting.
Pass `logger=your_logger` to use your application's logging configuration.

`received` is the time the request enters the middleware. `finished` marks
the return from sending the final ASGI response message, including the last
chunk of a streamed response. Background work after the response is outside
that interval. A request that exits before completion is logged with
`complete=False` and the status observed so far, or `None` if the middleware
saw no response start. The Papilio line uses the route template and excludes
raw query values, headers, and body content.
