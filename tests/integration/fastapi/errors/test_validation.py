import httpx
import pytest
from pydantic import field_validator
from pydantic_core import PydanticCustomError

from papilio_api.errors import InvalidInputError, ValidationIssue
from papilio_api.fastapi import BaseIn, Controller, FastAPI, post, problem_handlers
from papilio_api.fastapi.errors import RequestValidationError


class ProfileIn(BaseIn):
    name: str

    @field_validator("name")
    @classmethod
    def reject_fixture(cls, name: str) -> str:
        if name == "private-name":
            raise PydanticCustomError(
                "reserved_name", "Choose a public profile name.", {"marker": "internal-context"}
            )
        return name


@pytest.mark.anyio
async def test_validation_opt_in_maps_native_issues_for_each_batch_item() -> None:
    handled: list[int] = []
    issues = [
        ValidationIssue(("body", 0, "name"), "Choose a public profile name.", "reserved_name"),
        ValidationIssue(("body", 1, "name"), "Field required", "missing"),
    ]
    example = InvalidInputError(issues, "One or more request fields are invalid.")

    class Profiles(Controller):
        @post(
            "/profiles/batch",
            responses={
                422: {
                    "description": "Invalid profile batch",
                    "content": {"application/problem+json": {"example": example.to_problem()}},
                }
            },
        )
        async def create(self, data: list[ProfileIn]) -> list[ProfileIn]:
            handled.append(len(data))
            return data

    errors = problem_handlers(validation=True)
    app = FastAPI(controllers=[Profiles], exception_handlers=errors)
    transport = httpx.ASGITransport(app=app)
    invalid_data = [{"name": "private-name"}, {}]
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        accepted = await client.post("/profiles/batch", json=[{"name": "Alice"}])
        rejected = await client.post("/profiles/batch", json=invalid_data)
        openapi = await client.get("/openapi.json")

    native_app = FastAPI(controllers=[Profiles])
    native_transport = httpx.ASGITransport(app=native_app)
    async with httpx.AsyncClient(transport=native_transport, base_url="http://test") as client:
        native = await client.post("/profiles/batch", json=invalid_data)

    assert accepted.status_code == 200
    assert handled == [1]
    assert rejected.status_code == 422
    assert rejected.headers["content-type"] == "application/problem+json"
    assert "private-name" not in rejected.text
    assert "internal-context" not in rejected.text
    problem = rejected.json()
    assert problem["code"] == "invalid_input"
    assert problem["errors"] == [
        {"location": item["loc"], "code": item["type"], "detail": item["msg"]}
        for item in native.json()["detail"]
    ]
    assert problem["errors"][1]["location"] == ["body", 1, "name"]
    response = openapi.json()["paths"]["/profiles/batch"]["post"]["responses"]["422"]
    assert response["description"] == "Invalid profile batch"
    media_type = rejected.headers["content-type"]
    assert set(response["content"]) == {media_type}
    assert response["content"][media_type]["example"] == problem


@pytest.mark.anyio
async def test_problem_handlers_require_opt_in_for_native_validation() -> None:
    assert RequestValidationError not in problem_handlers()
    app = FastAPI(exception_handlers=problem_handlers())

    async def create(data: ProfileIn) -> ProfileIn:
        return data

    app.add_api_route("/profiles", create, methods=["POST"])

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        rejected = await client.post("/profiles", json={})

    assert rejected.status_code == 422
    assert rejected.headers["content-type"] == "application/json"
    assert rejected.json()["detail"][0]["loc"] == ["body", "name"]
