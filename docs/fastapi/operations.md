# Testing, readiness, and telemetry

## Readiness and request IDs

Follow the [FastAPI quickstart](README.md#install) to install the development
wheel and Uvicorn. Save this example as `app.py`. Replace `reports_ready()` with
a check of the dependencies your application needs to serve requests. The
example applies a half-second deadline and returns `503` if the check fails or
times out. The liveness route only checks that the app can answer.

```python
from asyncio import timeout
from collections.abc import Awaitable, Callable
from typing import Annotated

from papilio_api.errors import ServiceUnavailableError
from papilio_api.fastapi import FastAPI, problem_handlers
from papilio_api.fastapi.inputs import Query, Request
from papilio_api.fastapi.middleware import RequestIDMiddleware, RequestLoggingMiddleware
from papilio_api.fastapi.pagination import PageMeta, PageQry, page_result
from papilio_api.responses.pydantic import Page


def create_app(check: Callable[[], Awaitable[bool]]) -> FastAPI:
    app = FastAPI(
        exception_handlers=problem_handlers(),
        telemetry={"exclude": lambda scope: scope.get("path") in {"/livez", "/readyz"}},
    )
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

    @app.get("/livez", include_in_schema=False)
    async def live() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/readyz", include_in_schema=False)
    async def ready() -> dict[str, str]:
        try:
            async with timeout(0.5):
                available = await check()
        except TimeoutError:
            available = False
        if not available:
            raise ServiceUnavailableError("Reports are unavailable.", code="not_ready")
        return {"status": "ready"}

    @app.get("/reports")
    async def reports(request: Request, query: Annotated[PageQry, Query()]) -> Page[str, PageMeta]:
        reports = ["daily", "weekly"]
        items = reports[query.offset : query.offset + query.per_page]
        return page_result(request.url, query, items=items, total=len(reports))

    return app


async def reports_ready() -> bool:
    return True


app = create_app(reports_ready)
```

```bash
python -m uvicorn app:app
curl -i http://127.0.0.1:8000/livez
curl -i http://127.0.0.1:8000/readyz
curl -i 'http://127.0.0.1:8000/reports?per_page=1'
```

Both probes return `200` with the sample check. The reports request includes
an `X-Request-ID` header with the same value as the Papilio timing log.
See [Request ID](request-id.md) to access it from a route.

## Test with the native client

Install `httpx2` and `pytest` in the test environment for FastAPI's synchronous
`TestClient`. Save this as `test_app.py` next to `app.py`.

```python
from fastapi.testclient import TestClient

from app import create_app
from papilio_api.fastapi.pagination import PageMeta
from papilio_api.fastapi.testing import assert_headers, assert_page, assert_problem
from papilio_api.responses.pydantic import Page


async def reports_unavailable() -> bool:
    return False


def test_readiness_and_reports() -> None:
    with TestClient(create_app(reports_unavailable)) as client:
        assert client.get("/livez").status_code == 200
        unavailable = client.get("/readyz")
        problem = assert_problem(unavailable, status_code=503, code="not_ready")
        assert problem.detail == "Reports are unavailable."

        response = client.get("/reports?per_page=1")
        assert_headers(response, {"Content-Type": "application/json"})
        page = assert_page(response, Page[str, PageMeta])
        assert page.data == ["daily"]
        assert page.meta.links.next is not None
        next_page = assert_page(client.get(page.meta.links.next), Page[str, PageMeta])
        assert next_page.data == ["weekly"]
```

```bash
python -m pip install httpx2 pytest
python -m pytest test_app.py
```

The assertions also accept responses from HTTPX `AsyncClient` with
`ASGITransport`. `assert_problem()` and `assert_page()` return the validated
models so tests can check application-specific fields.

## Export telemetry

Papilio's `FastAPI` forwards `telemetry=` to FastAPI. The example excludes the
probe paths, leaving HTTP traces and metrics enabled for application routes.
You can provide your own OpenTelemetry providers or let FastAPI configure
exporters from the environment. For automatic export, install the native
FastAPI extra and set your collector's OTLP HTTP/protobuf base URL.

```bash
python -m pip install 'fastapi[opentelemetry]>=0.165.2,<1'
export FASTAPI_OTEL_AUTO_CONFIGURE=true
export OTEL_SERVICE_NAME=reports-api
export OTEL_EXPORTER_OTLP_ENDPOINT=https://collector.example.com
python -m uvicorn app:app
```

See [FastAPI OpenTelemetry](https://fastapi.tiangolo.com/advanced/opentelemetry/)
for provider configuration, sampling, and exporter credentials.
