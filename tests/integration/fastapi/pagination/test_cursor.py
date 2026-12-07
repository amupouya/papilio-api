from time import time
from typing import Annotated

import httpx
import pytest
from cryptography.fernet import Fernet

from papilio_api.fastapi import FastAPI
from papilio_api.fastapi.inputs import Field, Query, Request
from papilio_api.fastapi.pagination.cursor import (
    CursorPageMeta,
    CursorPager,
    CursorPosition,
    CursorQry,
)
from papilio_api.responses.pydantic import Page

_PAGES = {
    None: (["daily"], "weekly-position", None),
    CursorPosition("daily-position", "prev"): (["daily"], "weekly-position", None),
    CursorPosition("weekly-position", "next"): (["weekly"], "yearly-position", "daily-position"),
    CursorPosition("weekly-position", "prev"): (["weekly"], "yearly-position", "daily-position"),
    CursorPosition("yearly-position", "next"): (["yearly"], None, "weekly-position"),
}


class ReportQry(CursorQry):
    tag: list[str] = Field(default_factory=list)


def _app(key: bytes, *, scope: str = "reports") -> FastAPI:
    pager = CursorPager(key=key, scope=scope, ttl=900)
    app = FastAPI()

    @app.get("/reports")
    @app.get("/reports/other")
    async def reports(
        request: Request, query: Annotated[ReportQry, Query()]
    ) -> Page[str, CursorPageMeta]:
        position = pager.read(query.cursor, url=request.url)
        items, following, previous = _PAGES[position]
        return pager.result(
            request.url, items=items, next_position=following, prev_position=previous
        )

    return app


@pytest.mark.anyio
async def test_cursor_links_follow_both_directions_and_preserve_query_values() -> None:
    app = _app(Fernet.generate_key())
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.get("/reports?per_page=1&tag=api&tag=jobs")
        assert first.status_code == 200 and first.json()["data"] == ["daily"]
        links = first.json()["meta"]["links"]
        assert links["prev"] is None
        next_url = httpx.URL(links["next"])
        assert next_url.params.get_list("tag") == ["api", "jobs"]
        assert next_url.params["per_page"] == "1"
        assert "weekly-position" not in links["next"]

        middle = await client.get(next_url)
        assert middle.status_code == 200 and middle.json()["data"] == ["weekly"]
        links = middle.json()["meta"]["links"]
        assert len(httpx.URL(links["next"]).params.get_list("cursor")) == 1
        last = await client.get(links["next"])
        back = await client.get(links["prev"])

    assert last.status_code == 200 and last.json()["data"] == ["yearly"]
    assert last.json()["meta"]["links"]["next"] is None
    assert back.status_code == 200 and back.json()["data"] == ["daily"]


@pytest.mark.anyio
async def test_cursor_rejects_changed_tokens_and_other_request_contexts() -> None:
    key = Fernet.generate_key()
    app = _app(key)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.get("/reports?tag=api")
        assert first.status_code == 200
        next_url = httpx.URL(first.json()["meta"]["links"]["next"])
        token = next_url.params["cursor"]
        replacement = "A" if token[24] != "A" else "B"
        altered = token[:24] + replacement + token[25:]
        fernet = Fernet(key)
        payload = fernet.decrypt(token)
        expired = fernet.encrypt_at_time(payload, int(time()) - 901).decode("ascii")

        invalid_urls = (
            next_url.copy_set_param("cursor", altered),
            next_url.copy_set_param("cursor", expired),
            next_url.copy_set_param("tag", "jobs"),
            next_url.copy_with(path="/reports/other"),
        )
        for invalid_url in invalid_urls:
            response = await client.get(invalid_url)
            assert (response.status_code, response.json()) == (400, {"detail": "Invalid cursor."})

    other_scope = _app(key, scope="audit")
    other_transport = httpx.ASGITransport(app=other_scope)
    async with httpx.AsyncClient(transport=other_transport, base_url="http://test") as other_client:
        response = await other_client.get(next_url)
    assert (response.status_code, response.json()) == (400, {"detail": "Invalid cursor."})
