from collections.abc import AsyncGenerator, AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

import httpx
import pytest
from dishka import Provider, Scope, make_async_container, make_container

from papilio_api.errors import ConflictError, UnauthorizedError
from papilio_api.fastapi import Controller, Depends, FastAPI, get, problem_handlers
from papilio_api.fastapi.dependencies.dishka import (
    DishkaRoute,
    DishkaSyncRoute,
    FromDishka,
    inject,
    setup_dishka,
)
from papilio_api.fastapi.files import StreamingResponse
from papilio_api.fastapi.lifecycle import deprecated_route
from papilio_api.fastapi.security import BearerToken


@dataclass
class Session:
    closed: bool = False


class ReportProvider(Provider):
    def __init__(self) -> None:
        super().__init__()
        self.sessions: list[Session] = []
        self.provide(self.session, scope=Scope.REQUEST)

    async def session(self) -> AsyncIterator[Session]:
        session = Session()
        self.sessions.append(session)
        try:
            yield session
        finally:
            session.closed = True


class Reports(Controller):
    route_class = DishkaRoute

    @get("/stream")
    async def stream(self, session: FromDishka[Session]) -> StreamingResponse:
        async def chunks() -> AsyncIterator[bytes]:
            assert not session.closed
            yield b"report"

        return StreamingResponse(chunks())

    @get("/conflict")
    async def fail(self, session: FromDishka[Session]) -> None:
        assert not session.closed
        raise ConflictError("Report already exists.")


@pytest.mark.anyio
@pytest.mark.parametrize("legacy", [False, True])
async def test_dishka_keeps_request_scope_open_for_streams_and_closes_it_on_errors(
    legacy: bool,
) -> None:
    provider = ReportProvider()
    container = make_async_container(provider)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        try:
            yield
        finally:
            await container.close()

    handlers = problem_handlers()
    app = FastAPI(lifespan=lifespan, exception_handlers=handlers)
    if legacy:
        route_class = deprecated_route(since=datetime(2027, 1, 1, tzinfo=UTC), base=DishkaRoute)
        app.include_controller(Reports, deprecated=True, route_class=route_class)
    else:
        app.include_controller(Reports)
    setup_dishka(container, app)
    transport = httpx.ASGITransport(app=app)

    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            streamed = await client.get("/stream")
            failed = await client.get("/conflict")

    assert (streamed.status_code, streamed.content) == (200, b"report")
    assert streamed.headers.get("Deprecation") == ("@1798761600" if legacy else None)
    assert failed.status_code == 409
    assert len(provider.sessions) == 2
    assert provider.sessions[0].closed and provider.sessions[1].closed


class SyncReportProvider(Provider):
    def __init__(self) -> None:
        super().__init__()
        self.session = Session()
        self.provide(self.open_session, scope=Scope.REQUEST)

    def open_session(self) -> Iterator[Session]:
        try:
            yield self.session
        finally:
            self.session.closed = True


class SyncReports(Controller):
    route_class = DishkaSyncRoute

    @get("/reports")
    def reports(self, session: FromDishka[Session]) -> dict[str, bool]:
        return {"closed": session.closed}


@pytest.mark.anyio
async def test_dishka_sync_route_uses_the_native_sync_container() -> None:
    provider = SyncReportProvider()
    container = make_container(provider)
    app = FastAPI(controllers=[SyncReports])
    setup_dishka(container, app)
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/reports")
    finally:
        container.close()

    assert (response.status_code, response.json()) == (200, {"closed": False})
    assert provider.session.closed


@pytest.mark.anyio
async def test_bearer_token_composes_with_a_dishka_verifier_and_custom_error() -> None:
    provider = ReportProvider()
    container = make_async_container(provider)

    @inject
    async def current_user(token: BearerToken, session: FromDishka[Session]) -> str:
        assert not session.closed
        if token != "demo-token":
            raise UnauthorizedError(challenge='Bearer error="invalid_token"')
        return "alice"

    handlers = problem_handlers()
    app = FastAPI(exception_handlers=handlers)

    async def me(user: Annotated[str, Depends(current_user)]) -> str:
        return user

    app.add_api_route("/me", me, methods=["GET"])

    setup_dishka(container, app)
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            missing = await client.get("/me")
            assert provider.sessions == []
            invalid = await client.get("/me", headers={"Authorization": "Bearer invalid"})
            accepted = await client.get("/me", headers={"Authorization": "Bearer demo-token"})
    finally:
        await container.close()

    assert missing.status_code == invalid.status_code == 401
    assert invalid.headers["content-type"] == "application/problem+json"
    assert invalid.headers["WWW-Authenticate"] == 'Bearer error="invalid_token"'
    assert (accepted.status_code, accepted.json()) == (200, "alice")
    assert len(provider.sessions) == 2
    assert all(session.closed for session in provider.sessions)


@pytest.mark.anyio
async def test_key_receives_injected_values_and_validated_path() -> None:
    from papilio_api.fastapi.middleware import MemoryLimit
    from papilio_api.ratelimit import rate_limit

    class Tenant:
        name = "test"

    def report_key(_: object, item: int, tenant: Tenant) -> str:
        return f"{tenant.name}:{item}"

    class Reports(Controller):
        limits = [rate_limit("5/minute")]
        route_class = DishkaRoute
        path = "/reports"

        @get("/{item}")
        @rate_limit("1/minute", key=report_key)
        async def detail(self, item: int, tenant: FromDishka[Tenant]) -> str:
            return tenant.name

    provider = Provider(scope=Scope.REQUEST)
    provider.provide(Tenant)
    app = FastAPI(controllers=[Reports])
    app.add_middleware(MemoryLimit)
    async with make_async_container(provider) as container:
        setup_dishka(container, app)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            assert (await client.get("/reports/01")).status_code == 200
            assert (await client.get("/reports/1")).status_code == 429
            assert (await client.get("/reports/2")).status_code == 200
