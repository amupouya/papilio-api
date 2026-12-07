# Request ID

Use `RequestIDMiddleware` to share a server-generated ID between the HTTP
response and application code. With [request logging](logging.md) enabled,
the Papilio timing record includes the same ID.

Follow the [CLI setup](cli.md) and save this example as `app.py`.

```python
from papilio_api.fastapi import FastAPI
from papilio_api.fastapi.middleware import RequestID, RequestIDMiddleware, RequestLoggingMiddleware

app = FastAPI()
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RequestLoggingMiddleware)


@app.get("/reports/{report_id}")
async def report(report_id: int, request_id: RequestID) -> dict[str, int | str | None]:
    return {"id": report_id, "request_id": request_id}
```

```bash
papilio-fastapi run --entrypoint app:app
```

Send a request from another terminal.

```bash
curl -i http://127.0.0.1:8000/reports/1
```

The response body, the `X-Request-ID` response header, and the Papilio timing
line show the same ID. The two middleware classes can be registered in either
order. Use `RequestIDMiddleware` by itself if you only need the state and header.

`RequestID` reads the value already attached to request state. The dependency
returns `None` when the request has no ID in state. Enable `RequestIDMiddleware`
when your route needs a server-generated ID.

Each HTTP request receives a new ID from the app. The header is set on
responses that pass through the middleware, including handled HTTP errors.
