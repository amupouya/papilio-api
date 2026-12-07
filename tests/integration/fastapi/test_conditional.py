from dataclasses import dataclass

import httpx
import pytest

from papilio_api.fastapi import FastAPI
from papilio_api.fastapi.conditional import conditional_read, require_match
from papilio_api.fastapi.inputs import Request
from papilio_api.fastapi.responses import Response


@dataclass
class Report:
    title: str


@dataclass
class _Record:
    title: str = "Daily"
    version: int = 1
    reads: int = 0

    @property
    def etag(self) -> str:
        return f'"report,{self.version}"'


def _app(*, required: bool = False) -> tuple[FastAPI, _Record]:
    app = FastAPI()
    record = _Record()

    @app.get("/report", response_model=Report, responses={304: {"description": "Not modified"}})
    @app.head("/report", response_model=Report, include_in_schema=False)
    async def read(request: Request, response: Response) -> Report | Response:
        response.headers["Vary"] = "Accept-Language"
        response.headers["Cache-Control"] = "no-cache"
        cache_control = "private, max-age=0" if request.method == "GET" else None
        cached = conditional_read(request, response, record.etag, cache_control=cache_control)
        if cached is not None:
            return cached

        record.reads += 1
        return Report(title=record.title)

    @app.patch("/report")
    async def update(data: Report, request: Request, response: Response) -> Report:
        require_match(request, record.etag, required=required)
        record.title = data.title
        record.version += 1
        response.headers["ETag"] = record.etag
        return Report(title=record.title)

    return app, record


@pytest.mark.anyio
async def test_conditional_read_preserves_headers_without_building_the_body() -> None:
    app, record = _app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.get("/report")
        assert (first.status_code, first.json()) == (200, {"title": "Daily"})
        etag = first.headers["etag"]
        assert first.headers["cache-control"] == "private, max-age=0"

        cached = await client.get(
            "/report", headers=[("If-None-Match", '"older"'), ("If-None-Match", f"W/{etag}")]
        )
        head = await client.head("/report", headers={"If-None-Match": "*"})
        assert record.reads == 1
        unrelated = await client.get("/report", headers={"If-None-Match": '"older"'})

    for response in (cached, head):
        assert (response.status_code, response.content) == (304, b"")
        assert response.headers["etag"] == etag
        assert response.headers["vary"] == "Accept-Language"
    assert cached.headers["cache-control"] == "private, max-age=0"
    assert head.headers["cache-control"] == "no-cache"
    assert unrelated.status_code == 200 and record.reads == 2
    assert "content" not in app.openapi()["paths"]["/report"]["get"]["responses"]["304"]


@pytest.mark.anyio
async def test_required_match_checks_strong_tags_before_any_write() -> None:
    app, record = _app(required=True)
    etag = record.etag
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        data = {"title": "Weekly"}
        missing = await client.patch("/report", json=data)
        assert missing.status_code == 428
        for invalid in ('"older"', f"W/{etag}", f"{etag}, invalid"):
            rejected = await client.patch("/report", json=data, headers={"If-Match": invalid})
            assert rejected.status_code == 412
        assert (record.title, record.version) == ("Daily", 1)

        updated = await client.patch("/report", json=data, headers={"If-Match": f'"older", {etag}'})
        fresh = await client.get("/report", headers={"If-None-Match": etag})

    assert (updated.status_code, updated.headers["etag"]) == (200, '"report,2"')
    assert (fresh.status_code, fresh.json()) == (200, data)


@pytest.mark.anyio
async def test_optional_match_accepts_an_ordinary_write_or_an_existence_check() -> None:
    app, record = _app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        ordinary = await client.patch("/report", json={"title": "Weekly"})
        wildcard = await client.patch(
            "/report", json={"title": "Monthly"}, headers={"If-Match": "*"}
        )

    assert ordinary.status_code == wildcard.status_code == 200
    assert (record.title, record.version) == ("Monthly", 3)
