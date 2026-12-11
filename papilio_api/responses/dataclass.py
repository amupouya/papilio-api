from dataclasses import dataclass
from typing import Generic, Literal, TypeVar

from ._internal.envelope import ItemError
from ._internal.problem import ValidationIssueDetails

_Item = TypeVar("_Item")
_Meta = TypeVar("_Meta")


@dataclass(frozen=True, slots=True)
class Result(Generic[_Item]):
    """The data returned by a successful JSON response."""

    data: _Item
    success: Literal[True] = True


@dataclass(frozen=True, slots=True)
class PartialResult(Generic[_Item]):
    """The completed results and the failures of independently processed items."""

    data: _Item
    errors: list[ItemError]
    success: Literal[True] = True


@dataclass(frozen=True, slots=True)
class ResultMeta(Generic[_Item, _Meta]):
    """The data and typed metadata returned by a successful JSON response."""

    data: _Item
    meta: _Meta
    success: Literal[True] = True


@dataclass(frozen=True, slots=True)
class Page(Generic[_Item, _Meta]):
    """A list of items and the application's typed page metadata."""

    data: list[_Item]
    meta: _Meta
    success: Literal[True] = True


@dataclass(frozen=True, slots=True)
class Error(Generic[_Meta]):
    """An RFC 9457 error body with optional typed metadata."""

    type: str
    title: str
    status: int
    detail: str
    instance: str | None = None
    code: str | None = None
    errors: list[ValidationIssueDetails] | None = None
    meta: _Meta | None = None
    success: Literal[False] = False
