from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from litestar.datastructures import State

from papilio_api.litestar import Litestar, Router, get, patch, post
from papilio_api.litestar.conditional import conditional_read, require_match
from papilio_api.litestar.dependencies import Provide
from papilio_api.litestar.files import iter_upload
from papilio_api.litestar.inputs import MultipartBody, Request, UploadFile
from papilio_api.litestar.lifecycle import deprecation_headers
from papilio_api.litestar.middleware import (
    RateLimitConfig,
    RequestID,
    RequestIDMiddleware,
    request_id,
)
from papilio_api.litestar.responses import Response, Stream
from papilio_api.litestar.testing import AsyncTestClient, assert_headers


@pytest.mark.anyio
async def test_native_versioned_routes_compose_conditional_responses() -> None:
    etag = '"report,1"'
    legacy = deprecation_headers(
        since=datetime(2027, 1, 1, tzinfo=UTC),
        sunset=datetime(2027, 4, 1, tzinfo=UTC),
        migration_url="/guide/v2",
    )

    @get("/report", deprecated=True)
    async def detail(
        request: Request[object, object, State],
    ) -> Response[dict[str, int]] | Response[None]:
        cached = conditional_read(request, etag)
        if cached is not None:
            return cached
        return Response({"id": 1}, headers={"ETag": etag})

    @patch("/report")
    async def update(request: Request[object, object, State]) -> dict[str, int]:
        require_match(request, etag, required=True)
        return {"id": 2}

    @get("/export")
    async def export() -> Stream:
        return Stream(iter([b"report"]))

    @get("/report")
    async def latest() -> dict[str, int]:
        return {"id": 3}

    previous = Router(path="/v1", route_handlers=[detail, update, export], response_headers=legacy)
    active = Router(path="/v2", route_handlers=[latest])
    app = Litestar(route_handlers=[previous, active])
    async with AsyncTestClient(app=app) as client:
        original = await client.get("/v1/report")
        same = await client.get("/v1/report", headers={"If-None-Match": f"W/{etag}"})
        stale = await client.patch("/v1/report", headers={"If-Match": f"W/{etag}"})
        missing = await client.patch("/v1/report")
        valid = await client.patch("/v1/report", headers={"If-Match": etag})
        stream = await client.get("/v1/export")
        current = await client.get("/v2/report")

    assert (original.status_code, original.json()) == (200, {"id": 1})
    assert (same.status_code, same.content) == (304, b"")
    assert_headers(same, {"ETag": etag, **legacy})
    assert stale.status_code == 412 and missing.status_code == 428
    assert (valid.status_code, valid.json()) == (200, {"id": 2})
    assert stream.content == b"report"
    assert_headers(stream, legacy)
    assert "deprecation" not in current.headers
    paths = app.openapi_schema.to_schema()["paths"]
    assert paths["/v1/report"]["get"]["deprecated"] is True


@dataclass
class Document:
    file: UploadFile


@pytest.mark.anyio
async def test_request_id_upload_and_native_rate_limit() -> None:
    @post("/upload")
    async def upload(data: MultipartBody[Document], request_id: RequestID) -> dict[str, object]:
        chunks = [chunk.decode() async for chunk in iter_upload(data.file, chunk_size=2)]
        return {"chunks": chunks, "request_id": request_id}

    limiter = RateLimitConfig(rate_limit=("minute", 1))
    app = Litestar(
        route_handlers=[upload],
        dependencies={"request_id": Provide(request_id)},
        middleware=[RequestIDMiddleware(), limiter.middleware],
    )
    async with AsyncTestClient(app=app) as client:
        form = {"file": ("report.txt", b"report", "text/plain")}
        accepted = await client.post("/upload", files=form, headers={"X-Request-ID": "caller"})
        limited = await client.post("/upload", files=form)

    assert accepted.status_code == 201
    generated = accepted.headers["X-Request-ID"]
    assert generated != "caller"
    assert accepted.json() == {"chunks": ["re", "po", "rt"], "request_id": generated}
    assert limited.status_code == 429
