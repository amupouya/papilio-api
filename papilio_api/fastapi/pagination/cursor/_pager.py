from typing import TypeVar

from starlette.datastructures import URL

from ....responses.pydantic import Page
from ..._native import HTTPException
from .._links import PageLinks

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
    if error.name != "cryptography":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[fastapi-cursor] to use encrypted cursor pagination.",
        name=error.name,
    ) from error

_Item = TypeVar("_Item")


class CursorPager:
    """Read and create expiring cursor links for one application scope."""

    def __init__(self, *, key: str | bytes, scope: str, ttl: int) -> None:
        self._codec = CursorCodec(key=key, scope=scope, ttl=ttl)

    def read(self, token: str | None, *, url: URL) -> CursorPosition | None:
        """Return the bookmark and direction, or None for the first page."""
        if token is None:
            return None

        base_url = url.remove_query_params("cursor")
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
        """Wrap selected items with links for the available directions."""
        base_url = url.remove_query_params("cursor")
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
        link = url.include_query_params(cursor=token)
        return str(link)
