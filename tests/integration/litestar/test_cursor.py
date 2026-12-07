import pytest
from cryptography.fernet import Fernet
from litestar.datastructures import State

from papilio_api.litestar import Litestar, get
from papilio_api.litestar.inputs import Request
from papilio_api.litestar.pagination.cursor import CursorPageMeta, CursorPager, CursorQry
from papilio_api.litestar.testing import AsyncTestClient, assert_page
from papilio_api.responses.dataclass import Page


@pytest.mark.anyio
async def test_cursor_navigation_uses_native_urls_and_rejects_changed_filters() -> None:
    pager = CursorPager(key=Fernet.generate_key(), scope="reports", ttl=900)

    @get("/reports")
    async def reports(
        request: Request[object, object, State], cursor: CursorQry = None
    ) -> Page[str, CursorPageMeta]:
        position = pager.read(cursor, url=request.url)
        if position is None or position.direction == "prev":
            return pager.result(request.url, items=["daily"], next_position="weekly")
        return pager.result(request.url, items=["weekly"], prev_position="daily")

    app = Litestar(route_handlers=[reports])
    async with AsyncTestClient(app=app) as client:
        first_response = await client.get("/reports?tag=api&tag=jobs")
        first = assert_page(first_response, Page[str, CursorPageMeta])
        next_link = first.meta.links.next
        assert next_link is not None and "tag=api&tag=jobs" in next_link
        last = assert_page(await client.get(next_link), Page[str, CursorPageMeta])
        prev_link = last.meta.links.prev
        assert prev_link is not None and last.meta.links.next is None
        back = assert_page(await client.get(prev_link), Page[str, CursorPageMeta])
        invalid = await client.get(next_link.replace("tag=api", "tag=other"))

    assert first.data == back.data == ["daily"]
    assert last.data == ["weekly"]
    assert invalid.status_code == 400
