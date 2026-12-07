from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated, assert_type

import httpx
import pytest
from dishka import Provider, Scope, make_async_container

from papilio_api.errors import NotFoundError, TooManyRequestsError
from papilio_api.fastapi import Controller, Depends, FastAPI, get, post, problem_handlers
from papilio_api.fastapi.dependencies.dishka import FromDishka, inject, setup_dishka
from papilio_api.fastapi.inputs import Request
from papilio_api.fastapi.security import authenticate, authorize


@dataclass(frozen=True)
class User:
    id: str
    permissions: frozenset[str]


@pytest.mark.anyio
async def test_controller_and_handler_permissions_run_before_the_users_quota() -> None:
    read = frozenset({"reports:read"})
    export = frozenset({"reports:read", "reports:export"})
    users = {
        "outsider": User("alice", frozenset({"reports:export"})),
        "reader": User("alice", read),
        "exporter": User("alice", export),
        "another-exporter": User("bob", export),
    }
    verified: list[str] = []
    exported_by: list[str] = []

    async def verify(token: str) -> User | None:
        verified.append(token)
        return users.get(token)

    current_user = authenticate(verify)
    can_read = authorize(current_user, lambda user: "reports:read" in user.permissions)
    can_export = authorize(current_user, lambda user: "reports:export" in user.permissions)
    assert_type(can_export, Callable[..., Awaitable[User]])

    async def bind_quota_identity(
        request: Request, user: Annotated[User, Depends(current_user)]
    ) -> None:
        request.state.user_id = user.id

    def quota_key(request: Request) -> str:
        return str(request.state.user_id)

    quota_example = TooManyRequestsError(meta={"limit": 1, "remaining": 0})

    class Reports(Controller):
        path = "/reports"
        dependencies = (Depends(can_read), Depends(bind_quota_identity))

        @get("")
        async def list_reports(self, user: Annotated[User, Depends(current_user)]) -> str:
            return user.id

        @post(
            "/export",
            dependencies=[Depends(can_export)],
            rate_limit="1/minute",
            responses={
                401: {
                    "headers": {
                        "WWW-Authenticate": {"schema": {"type": "string"}, "example": "Bearer"}
                    },
                    "content": {"application/json": {"example": {"detail": "Not authenticated"}}},
                },
                403: {"content": {"application/json": {"example": {"detail": "Forbidden"}}}},
                429: {
                    "headers": {"Retry-After": {"schema": {"type": "integer", "minimum": 0}}},
                    "content": {
                        "application/problem+json": {"example": quota_example.to_problem()}
                    },
                },
            },
        )
        async def export(self, user: Annotated[User, Depends(can_export)]) -> str:
            exported_by.append(user.id)
            return user.id

    app = FastAPI(controllers=[Reports], rate_limit_key=quota_key)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        missing = await client.post("/reports/export")
        no_read = await client.get("/reports", headers={"Authorization": "Bearer outsider"})
        no_export = await client.post("/reports/export", headers={"Authorization": "Bearer reader"})
        allowed = await client.post("/reports/export", headers={"Authorization": "Bearer exporter"})
        limited = await client.post("/reports/export", headers={"Authorization": "Bearer exporter"})
        another = await client.post(
            "/reports/export", headers={"Authorization": "Bearer another-exporter"}
        )
        openapi = await client.get("/openapi.json")

    assert missing.status_code == 401
    assert no_read.status_code == no_export.status_code == 403
    assert (allowed.status_code, allowed.json()) == (200, "alice")
    assert (another.status_code, another.json()) == (200, "bob")
    assert limited.status_code == 429
    assert verified == ["outsider", "reader", "exporter", "exporter", "another-exporter"]
    assert exported_by == ["alice", "bob"]

    operation = openapi.json()["paths"]["/reports/export"]["post"]
    assert operation["security"] == [{"HTTPBearer": []}]
    responses = operation["responses"]
    for rejected in (missing, no_export, limited):
        documented = responses[str(rejected.status_code)]
        media_type = rejected.headers["content-type"]
        assert set(documented["content"]) == {media_type}
        assert documented["content"][media_type]["example"] == rejected.json()
    assert (
        responses["401"]["headers"]["WWW-Authenticate"]["example"]
        == missing.headers["www-authenticate"]
    )
    retry_after = responses["429"]["headers"]["Retry-After"]["schema"]
    assert retry_after["type"] == "integer"
    assert int(limited.headers["retry-after"]) >= retry_after["minimum"]


class ReportOwners:
    def can_read(self, report_id: str, user: User) -> bool:
        return report_id == "daily" and user.id == "alice"


@pytest.mark.anyio
async def test_controller_accepts_a_dishka_policy_with_path_parameters_and_its_own_error() -> None:
    async def verify(token: str) -> User | None:
        return User("alice", frozenset()) if token == "demo-token" else None

    current_user = authenticate(verify)

    @inject
    async def require_owner(
        report_id: str,
        user: Annotated[User, Depends(current_user)],
        owners: FromDishka[ReportOwners],
    ) -> None:
        if not owners.can_read(report_id, user):
            raise NotFoundError()

    class Reports(Controller):
        path = "/reports/{report_id}"
        dependencies = (Depends(require_owner),)

        @get("")
        async def show(self, report_id: str) -> str:
            return report_id

    provider = Provider()
    provider.provide(ReportOwners, scope=Scope.REQUEST)
    container = make_async_container(provider)
    app = FastAPI(controllers=[Reports], exception_handlers=problem_handlers())
    setup_dishka(container, app)
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"Authorization": "Bearer demo-token"}
            allowed = await client.get("/reports/daily", headers=headers)
            hidden = await client.get("/reports/annual", headers=headers)
    finally:
        await container.close()

    assert (allowed.status_code, allowed.json()) == (200, "daily")
    assert hidden.status_code == 404
    assert hidden.headers["content-type"] == "application/problem+json"
