from collections.abc import Mapping
from datetime import date, datetime
from typing import Generic, Literal, Self, TypeAlias, TypeVar

from papilio_tools.search import SortDirection

from ._sort import DIRECTIONS, sort_fields

try:
    from msgspec import Struct
except ModuleNotFoundError as error:
    if error.name != "msgspec":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[search,msgspec] to use msgspec search models.", name="msgspec"
    ) from error

_T = TypeVar("_T")
# Litestar inspects the unspecialized Struct before resolving its field types.
_Bound = TypeVar("_Bound")
_Field = TypeVar("_Field", bound=str)


class Option(Struct, Generic[_T], frozen=True, kw_only=True):
    value: _T
    label: str
    count: int


class SelectionOptions(Struct, Generic[_T], frozen=True, kw_only=True):
    options: list[Option[_T]]
    type: Literal["select"] = "select"


class BoolOption(SelectionOptions[bool], frozen=True, kw_only=True):
    @classmethod
    def from_counts(cls, counts: Mapping[bool, int], *, true_label: str, false_label: str) -> Self:
        true_count = counts.get(True, 0)
        false_count = counts.get(False, 0)
        options = [
            Option(value=True, label=true_label, count=true_count),
            Option(value=False, label=false_label, count=false_count),
        ]
        return cls(options=options)


class MultiSelectionOptions(Struct, Generic[_T], frozen=True, kw_only=True):
    options: list[Option[_T]]
    total: int
    batch_size: int
    type: Literal["multi_select"] = "multi_select"


class RangeOption(Struct, Generic[_Bound], frozen=True, kw_only=True, rename={"from_": "from"}):
    from_: _Bound | None
    to: _Bound | None
    type: Literal["range"] = "range"

    @classmethod
    def from_bounds(cls, bounds: tuple[_Bound | None, _Bound | None]) -> Self:
        start, end = bounds
        return cls(from_=start, to=end)


DateRangeOption: TypeAlias = RangeOption[date]
DateTimeRangeOption: TypeAlias = RangeOption[datetime]


class SortOptions(Struct, Generic[_Field], frozen=True, kw_only=True):
    options: tuple[str, ...]
    order_by: _Field
    order: SortDirection
    directions: tuple[SortDirection, ...] = DIRECTIONS

    @classmethod
    def from_literal(cls, fields: object, *, order_by: _Field, order: SortDirection) -> Self:
        options = sort_fields(fields)
        if order_by not in options:
            raise ValueError("Selected field is not a sort option.")
        return cls(options=options, order_by=order_by, order=order)
