from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, NotRequired, TypedDict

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
    detail: str
