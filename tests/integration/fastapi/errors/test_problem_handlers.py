import httpx
import pytest

from papilio_api.errors import NotFoundError, TooManyRequestsError
from papilio_api.fastapi import Controller, FastAPI, get, problem_handlers
from papilio_api.fastapi.testing import assert_headers, assert_problem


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

    assert_problem(missing, status_code=404)
    assert_headers(missing, {"Cache-Control": "no-store"})
    assert missing.json() == {
        "success": False,
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "Report was not found.",
    }
    with pytest.raises(AssertionError, match="Expected Content-Type"):
        assert_problem(absent_route, status_code=404)

    rate_limit = assert_problem(limited, status_code=429)
    assert_headers(limited, {"Retry-After": "3"})
    assert rate_limit.meta == {"limit": 10, "remaining": 0}
