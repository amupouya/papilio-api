from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import ClassVar, Literal, NotRequired, Protocol, TypedDict

from .problem import ValidationIssueDetails


class ErrorDetail(TypedDict):
    """Public details of a failed request."""

    code: str
    detail: str
    issues: NotRequired[list[ValidationIssueDetails]]
    meta: NotRequired[Mapping[str, object]]
    type: NotRequired[str]
    instance: NotRequired[str]


class Failure(TypedDict):
    """The JSON envelope for a failed request."""

    success: Literal[False]
    error: ErrorDetail


@dataclass(frozen=True, slots=True)
class ItemError:
    """The public failure of one independently processed item."""

    location: tuple[str | int, ...]
    code: str
    detail: str | None = None


class IndexedError(Protocol):
    """Minimum contract for an error associated with an input position."""

    code: ClassVar[str]
    index: int | None


def item_errors(
    errors: Iterable[IndexedError],
    *location: str | int,
    suffix: tuple[str | int, ...] = (),
) -> list[ItemError]:
    """Add input positions to a caller-owned request location."""
    items: list[ItemError] = []
    for error in errors:
        path = location
        if error.index is not None:
            path = (*location, error.index, *suffix)
        item = ItemError(path, error.code)
        items.append(item)
    return items
