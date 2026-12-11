import pytest
from litestar.testing import AsyncTestClient

from papilio_api.errors import ConflictError, UnauthorizedError
from papilio_api.litestar import Litestar, error_handlers, get, post
from papilio_api.litestar.inputs import JSONBody
from papilio_api.litestar.middleware import MemoryLimit
from papilio_api.responses import ItemError
from papilio_api.responses.msgspec import PartialResult


@post("/orders")
async def create_order(data: JSONBody[dict[str, int]]) -> dict[str, int]:
    return data


@get("/conflict")
async def conflict() -> None:
    raise ConflictError("Order exists.", code="order_exists", meta={"fields": ["number"]})


@get("/auth")
async def unauthorized() -> None:
    raise UnauthorizedError(challenge="Bearer")


@get("/crash")
async def crash() -> None:
    raise RuntimeError("private diagnostic")


@get("/reports")
async def reports() -> PartialResult[list[int]]:
    error = ItemError(("body", "items", 1), "missing", "Item was not found.")
    return PartialResult(data=[42], errors=[error])


@pytest.mark.anyio
async def test_error_handlers_cover_native_and_application_failures(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = Litestar(
        route_handlers=[create_order, conflict, unauthorized, crash, reports],
        exception_handlers=error_handlers(),
        logging_config=None,
    )
    async with AsyncTestClient(app) as client:
        rejected = await client.post("/orders", json={"quantity": "private input"})
        missing = await client.get("/absent")
        wrong_method = await client.get("/orders")
        duplicate = await client.get("/conflict")
        denied = await client.get("/auth")
        unexpected = await client.get("/crash")
        partial = await client.get("/reports")

    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "invalid_input"
    assert rejected.json()["error"]["issues"]
    assert "private input" not in rejected.text
    assert missing.json() == {
        "success": False,
        "error": {"code": "not_found", "detail": "Not Found"},
    }
    assert "POST" in wrong_method.headers["allow"]
    assert wrong_method.json()["error"]["code"] == "method_not_allowed"
    assert duplicate.json() == {
        "success": False,
        "error": {
            "code": "order_exists",
            "detail": "Order exists.",
            "meta": {"fields": ["number"]},
        },
    }
    assert denied.headers["www-authenticate"] == "Bearer"
    assert unexpected.status_code == 500
    assert unexpected.json() == {
        "success": False,
        "error": {"code": "internal_server_error", "detail": "Internal Server Error"},
    }
    assert "RuntimeError: private diagnostic" in caplog.text
    assert partial.json() == {
        "success": True,
        "data": [42],
        "errors": [
            {"location": ["body", "items", 1], "code": "missing", "detail": "Item was not found."}
        ],
    }
    for response in (rejected, missing, wrong_method, duplicate, denied, unexpected):
        assert response.headers["content-type"] == "application/json"
        assert set(response.json()) == {"success", "error"}


@pytest.mark.anyio
async def test_application_rate_limit_uses_app_error_format() -> None:
    app = Litestar(
        route_handlers=[reports],
        middleware=[MemoryLimit(quota="1/minute")],
        exception_handlers=error_handlers(),
    )
    async with AsyncTestClient(app) as client:
        assert (await client.get("/reports")).status_code == 200
        denied = await client.get("/reports")
    assert denied.status_code == 429
    assert int(denied.headers["retry-after"]) > 0
    assert denied.headers["content-type"] == "application/json"
    assert denied.json()["error"]["meta"] == {"limit": 1, "remaining": 0}
