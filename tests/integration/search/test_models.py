from datetime import date, datetime
from decimal import Decimal
from typing import Literal

import msgspec
import pytest
from pydantic import TypeAdapter

from papilio_api.search import dataclass as dc
from papilio_api.search import msgspec as ms
from papilio_api.search import pydantic as py

Fields = Literal["title", "length"]


def test_boolean_counts_and_custom_labels() -> None:
    plain = dc.BoolOption.from_counts({False: 2}, true_label="yes", false_label="no")
    model = py.BoolOption.from_counts({False: 2}, true_label="yes", false_label="no")
    struct = ms.BoolOption.from_counts({False: 2}, true_label="yes", false_label="no")
    expected = {
        "type": "select",
        "options": [
            {"value": True, "label": "yes", "count": 0},
            {"value": False, "label": "no", "count": 2},
        ],
    }
    assert msgspec.to_builtins(plain) == model.model_dump(mode="json") == expected
    assert msgspec.to_builtins(struct) == expected


def test_multiselect_accepts_user_supplied_values() -> None:
    choice = dc.Option(value="fr", label="French", count=4)
    plain = dc.MultiSelectionOptions(options=[choice], total=10, batch_size=1)
    model = py.MultiSelectionOptions[str].model_validate(plain)
    option = ms.Option(value="fr", label="French", count=4)
    struct = ms.MultiSelectionOptions(options=[option], total=10, batch_size=1)
    assert (
        msgspec.to_builtins(plain) == model.model_dump(mode="json") == msgspec.to_builtins(struct)
    )


def test_native_ranges_preserve_zero_null_and_precision() -> None:
    bounds = (Decimal("0.00"), Decimal("100.123456789123456789"))
    plain = dc.RangeOption[Decimal].from_bounds(bounds)
    model = py.RangeOption[Decimal].from_bounds(bounds)
    struct = ms.RangeOption[Decimal].from_bounds(bounds)
    expected = {"type": "range", "from": "0.00", "to": "100.123456789123456789"}
    assert msgspec.to_builtins(plain.as_dict()) == expected
    assert model.model_dump(mode="json", by_alias=True) == expected
    assert msgspec.to_builtins(struct) == expected
    assert py.RangeOption[int].from_bounds((0, None)).from_ == 0
    assert ms.RangeOption[float].from_bounds((None, 2.5)).to == 2.5


def test_temporal_ranges() -> None:
    day = date(2026, 1, 1)
    moment = datetime(2026, 1, 1, 12, 30)
    plain = dc.DateRangeOption.from_bounds((day, None))
    model = py.DateRangeOption.from_bounds((day, None))
    assert msgspec.to_builtins(plain.as_dict()) == model.model_dump(mode="json", by_alias=True)
    struct = ms.DateTimeRangeOption.from_bounds((None, moment))
    value = py.DateTimeRangeOption.from_bounds((None, moment))
    assert msgspec.to_builtins(struct) == value.model_dump(mode="json", by_alias=True)


def test_sorting_uses_literal_order() -> None:
    plain = dc.SortOptions[Fields].from_literal(Fields, order_by="length", order="desc")
    struct = ms.SortOptions[Fields].from_literal(Fields, order_by="length", order="desc")
    model = py.SortOptions[Fields].from_literal(Fields, order_by="length", order="desc")
    assert model.options == ("title", "length")
    assert model.directions == ("asc", "desc")
    assert msgspec.json.decode(msgspec.json.encode(plain)) == model.model_dump(mode="json")
    assert msgspec.json.decode(msgspec.json.encode(struct)) == model.model_dump(mode="json")
    assert TypeAdapter(py.SortOptions[Fields]).json_schema()["properties"]["order"]["enum"] == [
        "asc",
        "desc",
    ]


def test_reject_invalid_sort_declarations() -> None:
    with pytest.raises(TypeError):
        dc.SortOptions[str].from_literal(str, order_by="title", order="asc")
    with pytest.raises(ValueError):
        dc.SortOptions[str].from_literal(Fields, order_by="missing", order="asc")
