from typing import TypeAlias, TypeVar
from urllib.parse import parse_qsl, urlencode

from litestar.datastructures import URL
from litestar.exceptions import HTTPException
from litestar.params import FromQuery

from ...._http._page import PageLinks
from ....responses.dataclass import Page

try:
    from ...._http._cursor import (
        CursorCodec,
        Direction,
        InvalidCursorError,
        cursor_context,
    )
    from ...._http._cursor import (
        CursorPageMeta as CursorPageMeta,
    )
    from ...._http._cursor import (
        CursorPosition as CursorPosition,
    )
except ModuleNotFoundError as error:
    if error.name not in ("cryptography", "pydantic"):
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[litestar-cursor] to use encrypted cursor pagination.",
        name=error.name,
    ) from error

CursorQry: TypeAlias = FromQuery[str | None]
_Item = TypeVar("_Item")


def _query_url(url: URL, query: str) -> URL:
    return URL.from_components(
        scheme=url.scheme, netloc=url.netloc, path=url.path, query=query, fragment=url.fragment
    )


def _without_cursor(url: URL) -> URL:
    params = parse_qsl(url.query, keep_blank_values=True)
    query = urlencode([(key, value) for key, value in params if key != "cursor"])
    return _query_url(url, query)


class CursorPager:
    """Read and create expiring cursor links for one application scope."""

    def __init__(self, *, key: str | bytes, scope: str, ttl: int) -> None:
        self._codec = CursorCodec(key=key, scope=scope, ttl=ttl)

    def read(self, token: str | None, *, url: URL) -> CursorPosition | None:
        if token is None:
            return None

        base_url = _without_cursor(url)
        context = cursor_context(base_url.path, base_url.query)
        try:
            return self._codec.read(token, context=context)
        except InvalidCursorError:
            raise HTTPException(status_code=400, detail="Invalid cursor.") from None

    def result(
        self,
        url: URL,
        *,
        items: list[_Item],
        next_position: str | None = None,
        prev_position: str | None = None,
    ) -> Page[_Item, CursorPageMeta]:
        base_url = _without_cursor(url)
        context = cursor_context(base_url.path, base_url.query)
        next_link = self._link(base_url, context, next_position, "next")
        prev_link = self._link(base_url, context, prev_position, "prev")
        links = PageLinks(prev=prev_link, next=next_link)
        meta = CursorPageMeta(links=links)
        return Page(data=items, meta=meta)

    def _link(
        self, url: URL, context: str, position: str | None, direction: Direction
    ) -> str | None:
        if position is None:
            return None

        bookmark = CursorPosition(position, direction)
        token = self._codec.issue(bookmark, context=context)
        separator = "&" if url.query else ""
        query = f"{url.query}{separator}{urlencode({'cursor': token})}"
        link = _query_url(url, query)
        return str(link)
