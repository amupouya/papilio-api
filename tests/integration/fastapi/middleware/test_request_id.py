from logging import INFO, getLogger
from uuid import UUID

import httpx
import pytest

from papilio_api.errors import NotFoundError
from papilio_api.fastapi import FastAPI, problem_handlers
from papilio_api.fastapi.middleware import RequestID, RequestIDMiddleware, RequestLoggingMiddleware

logger = getLogger("papilio.tests.request_id")


@pytest.mark.anyio
@pytest.mark.parametrize("logging_outermost", [False, True])
async def test_request_id_is_shared_in_either_middleware_order(
    caplog: pytest.LogCaptureFixture, logging_outermost: bool
) -> None:
    handlers = problem_handlers()
    app = FastAPI(exception_handlers=handlers)
    if logging_outermost:
        app.add_middleware(RequestIDMiddleware)
        app.add_middleware(RequestLoggingMiddleware, logger=logger)
    else:
        app.add_middleware(RequestLoggingMiddleware, logger=logger)
        app.add_middleware(RequestIDMiddleware)

    async def report(request_id: RequestID, report_id: int) -> dict[str, str | None]:
        if report_id != 1:
            raise NotFoundError()
        return {"request_id": request_id}

    app.add_api_route("/reports/{report_id}", report, methods=["GET"])

    supplied = "812986f1a52546348e88895e4b920d2b"
    transport = httpx.ASGITransport(app=app)
    with caplog.at_level(INFO, logger=logger.name):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/reports/1", headers={"X-Request-ID": supplied})
            missing = await client.get("/reports/2")

    request_id = response.headers["X-Request-ID"]
    assert response.json() == {"request_id": request_id}
    assert UUID(request_id).version == 4
    assert request_id != supplied
    assert missing.status_code == 404
    missing_id = missing.headers["X-Request-ID"]
    assert missing_id != request_id
    assert [vars(record)["request_id"] for record in caplog.records] == [request_id, missing_id]


@pytest.mark.anyio
async def test_request_id_is_optional_without_middleware() -> None:
    app = FastAPI()

    @app.get("/report")
    async def report(request_id: RequestID) -> dict[str, str | None]:
        return {"request_id": request_id}

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/report", headers={"X-Request-ID": "client-supplied"})

    assert (response.status_code, response.json()) == (200, {"request_id": None})
