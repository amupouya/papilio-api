import httpx
import pytest

from papilio_api.errors import NotFoundError, TooManyRequestsError
from papilio_api.fastapi import Controller, FastAPI, get, problem_handlers


class MissingReport(Controller):
    @get("/reports/missing")
    async def read(self) -> None:
        raise NotFoundError("Report was not found.", headers={"Cache-Control": "no-store"})

    @get("/reports/limited")
    async def limited(self) -> None:
        raise TooManyRequestsError(retry_after=3, meta={"limit": 10, "remaining": 0})


@pytest.mark.anyio
async def test_problem_handler_renders_public_errors_and_preserves_headers() -> None:
    handlers = problem_handlers()
    app = FastAPI(controllers=[MissingReport], exception_handlers=handlers)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        missing = await client.get("/reports/missing")
        limited = await client.get("/reports/limited")
        absent_route = await client.get("/absent")

    assert missing.status_code == 404
    assert missing.headers["content-type"] == "application/problem+json"
    assert missing.headers["cache-control"] == "no-store"
    assert missing.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "Report was not found.",
    }
    assert absent_route.json() == {"detail": "Not Found"}
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "3"
    assert limited.headers["content-type"] == "application/problem+json"
    assert limited.json()["meta"] == {"limit": 10, "remaining": 0}
