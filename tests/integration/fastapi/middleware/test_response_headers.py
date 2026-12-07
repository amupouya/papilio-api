import httpx
import pytest
from fastapi import Response

from papilio_api.errors import NotFoundError
from papilio_api.fastapi import FastAPI, problem_handlers
from papilio_api.fastapi.middleware import ResponseHeadersMiddleware


@pytest.mark.anyio
async def test_response_headers_keep_explicit_route_values_and_cover_handled_errors() -> None:
    handlers = problem_handlers()
    app = FastAPI(exception_handlers=handlers)
    app.add_middleware(
        ResponseHeadersMiddleware,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )

    async def report(response: Response, report_id: int) -> dict[str, int]:
        if report_id != 1:
            raise NotFoundError()
        response.headers["cache-control"] = "private, max-age=60"
        return {"id": report_id}

    app.add_api_route("/reports/{report_id}", report, methods=["GET"])

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        report_response = await client.get("/reports/1")
        missing_response = await client.get("/reports/2")

    assert report_response.json() == {"id": 1}
    assert report_response.headers["Cache-Control"] == "private, max-age=60"
    assert report_response.headers["X-Content-Type-Options"] == "nosniff"
    assert missing_response.status_code == 404
    assert missing_response.headers["Cache-Control"] == "no-store"
    assert missing_response.headers["X-Content-Type-Options"] == "nosniff"
