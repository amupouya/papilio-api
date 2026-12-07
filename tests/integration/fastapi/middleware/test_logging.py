from collections.abc import AsyncIterator
from datetime import datetime
from logging import INFO, getLogger

import httpx
import pytest
from starlette.background import BackgroundTask

from papilio_api.errors import NotFoundError
from papilio_api.fastapi import FastAPI, problem_handlers
from papilio_api.fastapi.files import StreamingResponse
from papilio_api.fastapi.middleware import RequestLoggingMiddleware

logger = getLogger("papilio.tests.requests")


@pytest.mark.anyio
async def test_request_log_contains_route_status_and_timing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    handlers = problem_handlers()
    app = FastAPI(exception_handlers=handlers)
    app.add_middleware(RequestLoggingMiddleware, logger=logger)

    async def read(report_id: int) -> None:
        raise NotFoundError(meta={"resource": "report", "identifier": report_id})

    app.add_api_route("/reports/{report_id}", read, methods=["GET"])

    transport = httpx.ASGITransport(app=app)
    with caplog.at_level(INFO, logger=logger.name):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/reports/42?token=sample")

    assert response.status_code == 404
    (record,) = caplog.records
    details = vars(record)
    assert details["method"] == "GET"
    assert details["route"] == "/reports/{report_id}"
    assert details["status"] == 404
    assert details["response_complete"] is True
    assert details["duration_ms"] >= 0
    received_at = datetime.fromisoformat(details["received_at"])
    finished_at = datetime.fromisoformat(details["finished_at"])
    assert received_at <= finished_at
    assert details["request_id"]
    assert "token=" not in record.getMessage()


@pytest.mark.anyio
async def test_stream_logs_after_its_body_and_before_background_work(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = FastAPI()
    app.add_middleware(RequestLoggingMiddleware, logger=logger)

    async def body() -> AsyncIterator[bytes]:
        yield b"first\n"
        assert caplog.records == []
        yield b"last\n"

    async def background() -> None:
        (record,) = caplog.records
        assert vars(record)["response_complete"] is True

    async def stream() -> StreamingResponse:
        return StreamingResponse(body(), background=BackgroundTask(background))

    app.add_api_route("/stream", stream, methods=["GET"])

    transport = httpx.ASGITransport(app=app)
    with caplog.at_level(INFO, logger=logger.name):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/stream")

    assert response.content == b"first\nlast\n"
    assert len(caplog.records) == 1


@pytest.mark.anyio
async def test_log_marks_a_request_that_ends_before_a_response(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = FastAPI()
    app.add_middleware(RequestLoggingMiddleware, logger=logger)

    async def reports() -> None:
        raise RuntimeError("Unexpected report failure.")

    app.add_api_route("/reports", reports, methods=["GET"])

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    with caplog.at_level(INFO, logger=logger.name):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/reports")

    assert response.status_code == 500
    (record,) = caplog.records
    assert vars(record)["response_complete"] is False
    assert vars(record)["status"] is None
