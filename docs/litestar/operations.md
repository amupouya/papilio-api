# Tests and operations in Litestar

## Test routes

Install `httpx` and `pytest` in the test environment. Use the native test client
with the application from the [quickstart](README.md).

```python
from app import app
from papilio_api.litestar.testing import TestClient, assert_headers, assert_problem


def test_missing_report() -> None:
    with TestClient(app=app) as client:
        missing = client.get("/reports/2")
    assert_headers(missing, {"Content-Type": "application/problem+json"})
    problem = assert_problem(missing, status_code=404, code="report_not_found")
    assert problem.detail == "Report was not found."
```

Run `python -m pytest` after saving the example as `test_app.py`.
`AsyncTestClient` is also available. Use `assert_page(response, Model)` for a
typed native pagination result or an optional Papilio response model supported
by msgspec.

## Request IDs and logging

Use `RequestIDMiddleware` and the native dependency API to share a server
request ID with handlers. Select the fields for Litestar's own logging
middleware at setup.

```python
from papilio_api.litestar import Litestar, get
from papilio_api.litestar.dependencies import Provide
from papilio_api.litestar.middleware import (
    LoggingMiddlewareConfig,
    RequestID,
    RequestIDMiddleware,
    request_id,
)


@get("/report")
async def report(request_id: RequestID) -> dict[str, str | None]:
    return {"request_id": request_id}


logging = LoggingMiddlewareConfig(
    request_log_fields=("method", "path"),
    response_log_fields=("status_code", "headers"),
    response_headers_to_obfuscate={"Authorization", "X-API-Key", "Set-Cookie"},
)
app = Litestar(
    route_handlers=[report],
    middleware=[logging.middleware, RequestIDMiddleware()],
    dependencies={"request_id": Provide(request_id)},
)
```

Run the app with `python -m uvicorn app:app`. A request to `/report` supplies
the same value in the body and in `X-Request-ID`. The response log can include
that header through Litestar's logging configuration.

## Readiness and telemetry

Use a native endpoint for liveness and an application-owned async check for
readiness. Apply a deadline with `asyncio.timeout()` and return `503` when a
required resource is unavailable.

```python
from asyncio import timeout

from papilio_api.errors import ServiceUnavailableError
from papilio_api.litestar import Litestar, get, problem_handlers


async def reports_ready() -> bool:
    return True  # Replace with the application's dependency check.


@get("/livez", include_in_schema=False)
async def live() -> dict[str, str]:
    return {"status": "alive"}


@get("/readyz", include_in_schema=False)
async def ready() -> dict[str, str]:
    try:
        async with timeout(0.5):
            available = await reports_ready()
    except TimeoutError:
        available = False
    if not available:
        raise ServiceUnavailableError("Reports are unavailable.", code="not_ready")
    return {"status": "ready"}


app = Litestar(route_handlers=[live, ready], exception_handlers=problem_handlers())
```

For native metrics and tracing, install the `litestar-telemetry` extra and add
`OpenTelemetryPlugin(config=OpenTelemetryConfig(...))` from
`papilio_api.litestar.telemetry` to `Litestar(plugins=[...])`. Supply the
application's tracer and meter providers through the native configuration.
See [Litestar OpenTelemetry](https://docs.litestar.dev/2/usage/metrics/opentelemetry.html).
