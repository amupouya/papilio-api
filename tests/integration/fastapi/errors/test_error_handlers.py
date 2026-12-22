import httpx
import pytest
from fastapi import HTTPException
from pydantic import BaseModel

from papilio_api.errors import ConflictError, UnauthorizedError
from papilio_api.fastapi import Controller, FastAPI, error_handlers, get
from papilio_api.fastapi.middleware import MemoryLimit
from papilio_api.ratelimit import rate_limit
from papilio_api.responses import ItemError
from papilio_api.responses.pydantic import PartialResult


class Order(BaseModel):
    quantity: int


async def create_order(order: Order) -> Order:
    return order


async def conflict() -> None:
    raise ConflictError("Order exists.", code="order_exists", meta={"fields": ["number"]})


async def unauthorized() -> None:
    raise UnauthorizedError(challenge="Bearer")


async def native_error() -> None:
    raise HTTPException(418, detail={"hint": "Use a teapot."}, headers={"X-Test": "native"})


async def crash() -> None:
    raise RuntimeError("private diagnostic")


class Reports(Controller):
    @get("/reports")
    @rate_limit("1/minute")
    async def reports(self) -> PartialResult[list[int]]:
        error = ItemError(("body", "items", 1), "missing", "Item was not found.")
        return PartialResult(data=[42], errors=[error])


@pytest.mark.anyio
async def test_error_handlers_cover_native_and_application_failures() -> None:
    app = FastAPI(controllers=[Reports], exception_handlers=error_handlers())
    app.add_middleware(MemoryLimit)
    app.add_api_route("/orders", create_order, methods=["POST"])
    app.add_api_route("/conflict", conflict)
    app.add_api_route("/auth", unauthorized)
    app.add_api_route("/native", native_error)
    app.add_api_route("/crash", crash)
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        rejected = await client.post("/orders", json={"quantity": "private input"})
        missing = await client.get("/absent")
        wrong_method = await client.get("/orders")
        duplicate = await client.get("/conflict")
        denied = await client.get("/auth")
        native = await client.get("/native")
        unexpected = await client.get("/crash")
        partial = await client.get("/reports")
        rate_limited = await client.get("/reports")

    assert rejected.status_code == 422
    assert rejected.json()["error"]["code"] == "invalid_input"
    assert rejected.json()["error"]["issues"][0]["location"] == ["body", "quantity"]
    assert "private input" not in rejected.text
    assert missing.json() == {
        "success": False,
        "error": {"code": "not_found", "detail": "Not Found"},
    }
    assert wrong_method.headers["allow"] == "POST"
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
    assert native.headers["x-test"] == "native"
    assert native.json()["error"]["meta"] == {"detail": {"hint": "Use a teapot."}}
    assert unexpected.status_code == 500
    assert unexpected.json() == {
        "success": False,
        "error": {"code": "internal_server_error", "detail": "Internal Server Error"},
    }
    assert partial.status_code == 200
    assert partial.json() == {
        "success": True,
        "data": [42],
        "errors": [
            {"location": ["body", "items", 1], "code": "missing", "detail": "Item was not found."}
        ],
    }
    assert rate_limited.status_code == 429
    assert int(rate_limited.headers["retry-after"]) > 0
    assert rate_limited.json()["error"]["code"] == "too_many_requests"
    for response in (
        rejected,
        missing,
        wrong_method,
        duplicate,
        denied,
        native,
        unexpected,
        rate_limited,
    ):
        assert response.headers["content-type"] == "application/json"
        assert set(response.json()) == {"success", "error"}


@pytest.mark.anyio
async def test_application_rate_limit_uses_app_error_format() -> None:
    app = FastAPI(exception_handlers=error_handlers())
    app.add_middleware(MemoryLimit, quota="1/minute")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/openapi.json")).status_code == 200
        denied = await client.get("/openapi.json")
    assert denied.status_code == 429
    assert int(denied.headers["retry-after"]) > 0
    assert denied.headers["content-type"] == "application/json"
    assert denied.json()["error"]["meta"] == {"limit": 1, "remaining": 0}
