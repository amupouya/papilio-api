from dataclasses import dataclass
from typing import Generic, TypeVar

_Item = TypeVar("_Item")
_Meta = TypeVar("_Meta")


@dataclass(frozen=True, slots=True)
class Result(Generic[_Item]):
    """The data returned by a successful JSON response."""

    data: _Item


@dataclass(frozen=True, slots=True)
class ResultMeta(Generic[_Item, _Meta]):
    """The data and typed metadata returned by a successful JSON response."""

    data: _Item
    meta: _Meta


@dataclass(frozen=True, slots=True)
class Page(Generic[_Item, _Meta]):
    """A list of items and the application's typed page metadata."""

    data: list[_Item]
    meta: _Meta
