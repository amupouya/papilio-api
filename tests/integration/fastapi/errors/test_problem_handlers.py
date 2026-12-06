import httpx
import pytest

from papilio_api.errors import NotFound
from papilio_api.fastapi import Controller, FastAPI, get, problem_handlers


class MissingReport(Controller):
    @get("/reports/missing")
    async def read(self) -> None:
        raise NotFound("Report was not found.", headers={"Cache-Control": "no-store"})


@pytest.mark.anyio
async def test_problem_handler_renders_public_errors_and_preserves_headers() -> None:
    handlers = problem_handlers()
    app = FastAPI(controllers=[MissingReport], exception_handlers=handlers)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        missing = await client.get("/reports/missing")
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
