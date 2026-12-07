from dataclasses import dataclass
from hashlib import sha256
from typing import Literal, TypeVar

from pydantic import BaseModel, ValidationError
from starlette.datastructures import URL

from ....responses.pydantic import Page
from ..._native import HTTPException
from .._links import PageLinks

try:
    from cryptography.fernet import Fernet, InvalidToken
except ModuleNotFoundError as error:
    if error.name != "cryptography":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[fastapi-cursor] to use encrypted cursor pagination.",
        name=error.name,
    ) from error

_Item = TypeVar("_Item")
_Direction = Literal["next", "prev"]


@dataclass(frozen=True, slots=True)
class CursorPosition:
    """The application's bookmark and the direction to read from it."""

    position: str
    direction: _Direction


@dataclass(frozen=True, slots=True)
class CursorPageMeta:
    """Links for a cursor page."""

    links: PageLinks


class _CursorToken(BaseModel):
    scope: str
    context: str
    position: CursorPosition


def _url_context(url: URL) -> str:
    context = f"{url.path}?{url.query}"
    return sha256(context.encode()).hexdigest()


class CursorPager:
    """Read and create expiring cursor links for one application scope."""

    def __init__(self, *, key: str | bytes, scope: str, ttl: int) -> None:
        if ttl <= 0:
            raise ValueError("Cursor lifetime must be positive.")
        self._fernet = Fernet(key)
        self._scope = scope
        self._ttl = ttl

    def read(self, token: str | None, *, url: URL) -> CursorPosition | None:
        """Return the bookmark and direction, or None for the first page."""
        if token is None:
            return None

        try:
            payload = self._fernet.decrypt(token, ttl=self._ttl)
            cursor = _CursorToken.model_validate_json(payload)
        except (InvalidToken, ValidationError):
            raise HTTPException(status_code=400, detail="Invalid cursor.") from None

        base_url = url.remove_query_params("cursor")
        if cursor.scope != self._scope or cursor.context != _url_context(base_url):
            raise HTTPException(status_code=400, detail="Invalid cursor.")
        return cursor.position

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
        context = _url_context(base_url)
        next_link = self._link(base_url, context, next_position, "next")
        prev_link = self._link(base_url, context, prev_position, "prev")
        links = PageLinks(prev=prev_link, next=next_link)
        meta = CursorPageMeta(links=links)
        return Page(data=items, meta=meta)

    def _link(
        self, url: URL, context: str, position: str | None, direction: _Direction
    ) -> str | None:
        if position is None:
            return None

        bookmark = CursorPosition(position, direction)
        cursor = _CursorToken(scope=self._scope, context=context, position=bookmark)
        payload = cursor.model_dump_json().encode()
        token = self._fernet.encrypt(payload).decode("ascii")
        return str(url.include_query_params(cursor=token))
