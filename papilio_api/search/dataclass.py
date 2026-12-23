from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Generic, Literal, Self, TypeAlias, TypeVar

from papilio_tools.search import SortDirection

from ._sort import DIRECTIONS, sort_fields

_T = TypeVar("_T")
_Bound = TypeVar("_Bound", bound=int | float | Decimal | date)
_Field = TypeVar("_Field", bound=str)


@dataclass(frozen=True, slots=True, kw_only=True)
class Option(Generic[_T]):
    value: _T
    label: str
    count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class SelectionOptions(Generic[_T]):
    options: list[Option[_T]]
    type: Literal["select"] = "select"


@dataclass(frozen=True, slots=True, kw_only=True)
class BoolOption(SelectionOptions[bool]):
    @classmethod
    def from_counts(cls, counts: Mapping[bool, int], *, true_label: str, false_label: str) -> Self:
        true_count = counts.get(True, 0)
        false_count = counts.get(False, 0)
        options = [
            Option(value=True, label=true_label, count=true_count),
            Option(value=False, label=false_label, count=false_count),
        ]
        return cls(options=options)


@dataclass(frozen=True, slots=True, kw_only=True)
class MultiSelectionOptions(Generic[_T]):
    options: list[Option[_T]]
    total: int
    batch_size: int
    type: Literal["multi_select"] = "multi_select"


@dataclass(frozen=True, slots=True, kw_only=True)
class RangeOption(Generic[_Bound]):
    from_: _Bound | None
    to: _Bound | None
    type: Literal["range"] = "range"

    @classmethod
    def from_bounds(cls, bounds: tuple[_Bound | None, _Bound | None]) -> Self:
        start, end = bounds
        return cls(from_=start, to=end)

    def as_dict(self) -> dict[str, _Bound | str | None]:
        """Use the public key for encoders without field alias support."""
        return {"type": self.type, "from": self.from_, "to": self.to}


DateRangeOption: TypeAlias = RangeOption[date]
DateTimeRangeOption: TypeAlias = RangeOption[datetime]


@dataclass(frozen=True, slots=True, kw_only=True)
class SortOptions(Generic[_Field]):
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
