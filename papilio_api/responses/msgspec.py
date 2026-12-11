from typing import Generic, Literal, TypeVar

from ._internal.envelope import ItemError
from ._internal.problem import ValidationIssueDetails

try:
    from msgspec import UNSET, Struct, UnsetType
except ModuleNotFoundError as error:
    if error.name != "msgspec":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[msgspec] to use msgspec response models.", name=error.name
    ) from error

_Item = TypeVar("_Item")
_Meta = TypeVar("_Meta")


class Result(Struct, Generic[_Item], frozen=True):
    """The data returned by a successful JSON response."""

    data: _Item
    success: Literal[True] = True


class PartialResult(Struct, Generic[_Item], frozen=True):
    """The completed results and the failures of independently processed items."""

    data: _Item
    errors: list[ItemError]
    success: Literal[True] = True


class ResultMeta(Struct, Generic[_Item, _Meta], frozen=True):
    """The data and typed metadata returned by a successful JSON response."""

    data: _Item
    meta: _Meta
    success: Literal[True] = True


class Page(Struct, Generic[_Item, _Meta], frozen=True):
    """A list of items and the application's typed page metadata."""

    data: list[_Item]
    meta: _Meta
    success: Literal[True] = True


class Error(Struct, Generic[_Meta], frozen=True):
    """An RFC 9457 error body with optional typed metadata."""

    type: str
    title: str
    status: int
    detail: str
    instance: str | UnsetType = UNSET
    code: str | UnsetType = UNSET
    errors: list[ValidationIssueDetails] | UnsetType = UNSET
    meta: _Meta | UnsetType = UNSET
    success: Literal[False] = False


DefaultError = Error[dict[str, object]]
