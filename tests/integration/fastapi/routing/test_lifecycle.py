from datetime import UTC, datetime, timedelta, timezone

import httpx
import pytest

from papilio_api.fastapi import Controller, FastAPI, Router, get
from papilio_api.fastapi.lifecycle import deprecated_route
from papilio_api.fastapi.responses import Response, StreamingResponse

_SINCE = datetime(2027, 1, 1, 3, 30, tzinfo=timezone(timedelta(hours=3, minutes=30)))
_SUNSET = datetime(2027, 4, 1, tzinfo=UTC)
_MIGRATION_URL = "/guides/reports-v2"


@pytest.mark.anyio
async def test_lifecycle_can_be_applied_to_a_route_controller_or_router() -> None:
    legacy = deprecated_route(since=_SINCE, sunset=_SUNSET, migration_url=_MIGRATION_URL)
    route_only = deprecated_route(since=_SINCE)

    class Reports(Controller):
        path = "/reports"

        @get("")
        async def reports(self, response: Response) -> dict[str, int]:
            response.headers["Link"] = '</reports>; rel="collection"'
            return {"total": 1}

        @get("/archived", deprecated=True, route_class_override=route_only, status_code=204)
        async def archived(self) -> Response:
            return Response(status_code=204)

    class LegacyReports(Reports):
        path = "/legacy-reports"
        deprecated = True
        route_class = legacy

    exports = Router(prefix="/exports", deprecated=True, route_class=legacy)

    @exports.get("")
    async def stream() -> StreamingResponse:
        return StreamingResponse(iter([b"report"]))

    @exports.get("/cached", status_code=304)
    async def cached() -> Response:
        return Response(status_code=304, headers={"ETag": '"report-1"'})

    app = FastAPI(controllers=[LegacyReports])
    app.include_controller(Reports, prefix="/v1", deprecated=True, route_class=legacy)
    app.include_controller(Reports, prefix="/v2")
    app.include_router(exports, prefix="/v1")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        module = await client.get("/legacy-reports")
        version = await client.get("/v1/reports")
        active = await client.get("/v2/reports")
        archived = await client.get("/v1/reports/archived")
        exported = await client.get("/v1/exports")
        unchanged = await client.get("/v1/exports/cached")

    assert [response.status_code for response in (module, version, exported, unchanged)] == [
        200,
        200,
        200,
        304,
    ]
    for response in (module, version, exported, unchanged):
        assert response.headers["deprecation"] == "@1798761600"
        assert response.headers["sunset"] == "Thu, 01 Apr 2027 00:00:00 GMT"
        assert f'<{_MIGRATION_URL}>; rel="deprecation"' in response.headers.get_list("link")

    assert (archived.status_code, archived.content) == (204, b"")
    assert archived.headers["deprecation"] == "@1798761600"
    assert "sunset" not in archived.headers and "link" not in archived.headers
    assert '</reports>; rel="collection"' in version.headers.get_list("link")
    assert exported.content == b"report"
    assert unchanged.content == b"" and unchanged.headers["etag"] == '"report-1"'
    assert active.status_code == 200 and "deprecation" not in active.headers

    paths = app.openapi()["paths"]
    for path in ("/legacy-reports", "/v1/reports", "/v1/reports/archived", "/v1/exports"):
        assert paths[path]["get"]["deprecated"] is True
    assert not paths["/v2/reports"]["get"].get("deprecated", False)


def test_invalid_lifecycle_configuration_fails_at_setup() -> None:
    with pytest.raises(ValueError, match="since must include a timezone"):
        deprecated_route(since=_SINCE.replace(tzinfo=None))
    with pytest.raises(ValueError, match="sunset must include a timezone"):
        deprecated_route(since=_SINCE, sunset=_SUNSET.replace(tzinfo=None))
    with pytest.raises(ValueError, match="sunset must be on or after since"):
        deprecated_route(since=_SUNSET, sunset=_SINCE)
    with pytest.raises(ValueError, match="migration_url must be a non-empty ASCII URI reference"):
        deprecated_route(since=_SINCE, migration_url="/guides/v2\r\n")
