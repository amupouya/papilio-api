from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Generic, Literal, Self, TypeAlias, TypeVar

from papilio_tools.search import SortDirection

from ._sort import DIRECTIONS, sort_fields

try:
    from pydantic import BaseModel, ConfigDict, Field
except ModuleNotFoundError as error:
    if error.name != "pydantic":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[search,pydantic] to use pydantic search models.", name="pydantic"
    ) from error

_T = TypeVar("_T")
_Bound = TypeVar("_Bound", bound=int | float | Decimal | date)
_Field = TypeVar("_Field", bound=str)


class Option(BaseModel, Generic[_T]):
    model_config = ConfigDict(from_attributes=True)

    value: _T
    label: str
    count: int


class SelectionOptions(BaseModel, Generic[_T]):
    model_config = ConfigDict(from_attributes=True)

    options: list[Option[_T]]
    type: Literal["select"] = "select"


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


class MultiSelectionOptions(BaseModel, Generic[_T]):
    model_config = ConfigDict(from_attributes=True)

    options: list[Option[_T]]
    total: int
    batch_size: int
    type: Literal["multi_select"] = "multi_select"


class RangeOption(BaseModel, Generic[_Bound]):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    from_: Annotated[_Bound | None, Field(alias="from")]
    to: _Bound | None
    type: Literal["range"] = "range"

    @classmethod
    def from_bounds(cls, bounds: tuple[_Bound | None, _Bound | None]) -> Self:
        start, end = bounds
        return cls(from_=start, to=end)


DateRangeOption: TypeAlias = RangeOption[date]
DateTimeRangeOption: TypeAlias = RangeOption[datetime]


class SortOptions(BaseModel, Generic[_Field]):
    model_config = ConfigDict(from_attributes=True)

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
