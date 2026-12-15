from dataclasses import dataclass
from hashlib import sha256
from typing import Literal

from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, ValidationError

from ._page import PageLinks

Direction = Literal["next", "prev"]


@dataclass(frozen=True, slots=True)
class CursorPosition:
    """The application's bookmark and the direction to read from it."""

    position: str
    direction: Direction


@dataclass(frozen=True, slots=True)
class CursorPageMeta:
    """Links for a cursor page."""

    links: PageLinks


class _CursorToken(BaseModel):
    scope: str
    context: str
    position: CursorPosition


class InvalidCursorError(ValueError):
    """The token is invalid for this cursor page."""


def cursor_context(path: str, query: str) -> str:
    encoded = f"{path}?{query}".encode()
    return sha256(encoded).hexdigest()


class CursorCodec:
    def __init__(self, *, key: str | bytes, scope: str, ttl: int) -> None:
        if ttl <= 0:
            raise ValueError("Cursor lifetime must be positive.")
        self._fernet = Fernet(key)
        self._scope = scope
        self._ttl = ttl

    def read(self, token: str, *, context: str) -> CursorPosition:
        try:
            payload = self._fernet.decrypt(token, ttl=self._ttl)
            cursor = _CursorToken.model_validate_json(payload)
        except (InvalidToken, ValidationError):
            raise InvalidCursorError("Invalid cursor.") from None

        if cursor.scope != self._scope or cursor.context != context:
            raise InvalidCursorError("Invalid cursor.")
        return cursor.position

    def issue(self, position: CursorPosition, *, context: str) -> str:
        cursor = _CursorToken(scope=self._scope, context=context, position=position)
        payload = cursor.model_dump_json().encode()
        return self._fernet.encrypt(payload).decode("ascii")
