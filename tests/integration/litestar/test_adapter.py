from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated

import msgspec
import pytest
from dishka import Provider, Scope, make_async_container
from litestar.testing import AsyncTestClient
from pydantic import BaseModel

from papilio_api.errors import NotFoundError
from papilio_api.litestar import Controller, Litestar, get, post, problem_handlers
from papilio_api.litestar.dependencies.dishka import FromDishka, inject, setup_dishka
from papilio_api.litestar.inputs import FromQuery, JSONBody, PathParameter
from papilio_api.responses.msgspec import Result
from papilio_api.val import msgspec as msgspec_val
from papilio_api.val import pydantic as pydantic_val


@dataclass
class Report:
    id: msgspec_val.PositiveInt


class StructReport(msgspec.Struct):
    id: msgspec_val.PositiveInt


class ModelReport(BaseModel):
    id: pydantic_val.PositiveInt


class ReportsService:
    closed = False

    def read(self, report_id: int) -> Report:
        assert not self.closed
        if report_id != 1:
            raise NotFoundError("Report was not found.", headers={"Cache-Control": "no-store"})
        return Report(id=report_id)


class ReportsProvider(Provider):
    def __init__(self) -> None:
        super().__init__()
        self.services: list[ReportsService] = []
        self.provide(self.service, scope=Scope.REQUEST)

    async def service(self) -> AsyncIterator[ReportsService]:
        service = ReportsService()
        self.services.append(service)
        try:
            yield service
        finally:
            service.closed = True


class ReportsController(Controller):
    path = "/reports"

    @get("/{report_id:int}")
    @inject
    async def detail(
        self, report_id: Annotated[int, PathParameter(gt=0)], service: FromDishka[ReportsService]
    ) -> Result[Report]:
        return Result(data=service.read(report_id))

    @get("")
    async def list_tags(self, tag: FromQuery[list[str]]) -> list[str]:
        return tag


@post("/dataclass")
async def dataclass_input(data: JSONBody[Report]) -> Report:
    return data


@post("/msgspec")
async def msgspec_input(data: JSONBody[StructReport]) -> StructReport:
    return data


@post("/pydantic")
async def pydantic_input(data: JSONBody[ModelReport]) -> ModelReport:
    return data


@pytest.mark.anyio
async def test_native_controller_problems_and_dishka_scope() -> None:
    provider = ReportsProvider()
    container = make_async_container(provider)
    app = Litestar(
        route_handlers=[ReportsController],
        exception_handlers=problem_handlers(validation=True),
        on_shutdown=[container.close],
    )
    setup_dishka(container=container, app=app)

    async with AsyncTestClient(app=app) as client:
        found = await client.get("/reports/1")
        missing = await client.get("/reports/2")
        invalid = await client.get("/reports/0")
        tags = await client.get("/reports?tag=api&tag=jobs")

    assert (found.status_code, found.json()) == (200, {"data": {"id": 1}, "success": True})
    assert missing.status_code == 404
    assert missing.headers["content-type"] == "application/problem+json"
    assert missing.headers["cache-control"] == "no-store"
    assert missing.json()["success"] is False
    assert missing.json()["detail"] == "Report was not found."
    assert invalid.status_code == 400
    assert invalid.json()["success"] is False
    assert invalid.json()["errors"][0]["location"] == ["path", "report_id"]
    assert tags.json() == ["api", "jobs"]
    assert len(provider.services) == 2 and all(service.closed for service in provider.services)
    parameters = app.openapi_schema.to_schema()["paths"]["/reports/{report_id}"]["get"][
        "parameters"
    ]
    assert parameters[0]["schema"]["exclusiveMinimum"] == 0


@pytest.mark.anyio
async def test_native_body_parsers_keep_the_selected_model_engine() -> None:
    app = Litestar(route_handlers=[dataclass_input, msgspec_input, pydantic_input])
    async with AsyncTestClient(app=app) as client:
        for path in ("/dataclass", "/msgspec", "/pydantic"):
            created = await client.post(path, json={"id": 1})
            invalid = await client.post(path, json={"id": 0})
            assert (created.status_code, created.json()) == (201, {"id": 1})
            assert invalid.status_code == 400
