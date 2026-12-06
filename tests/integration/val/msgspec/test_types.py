from dataclasses import dataclass

import msgspec
import pytest

from papilio_api.val import msgspec as val


@dataclass
class Data:
    page_size: val.PerPage
    report_ids: val.Ids


class Struct(msgspec.Struct):
    page_size: val.PerPage
    report_ids: val.Ids


def test_msgspec_validates_structs_and_dataclasses() -> None:
    data = {"page_size": 100, "report_ids": [2**63 - 1]}
    assert msgspec.convert(data, type=Struct).report_ids == [2**63 - 1]
    assert msgspec.convert(data, type=Data) == Data(page_size=100, report_ids=[2**63 - 1])

    invalid_inputs: list[dict[str, int | list[int]]] = [
        {"page_size": 101, "report_ids": [1]},
        {"page_size": 1, "report_ids": []},
        {"page_size": 1, "report_ids": [0]},
    ]
    for invalid in invalid_inputs:
        with pytest.raises(msgspec.ValidationError):
            msgspec.convert(invalid, type=Struct)
        with pytest.raises(msgspec.ValidationError):
            msgspec.convert(invalid, type=Data)


def test_msgspec_schema_preserves_bounds_and_regex() -> None:
    assert msgspec.json.schema(val.Int)["maximum"] == 2**31 - 1
    assert msgspec.json.schema(val.Slug)["pattern"] == r"^[a-z0-9-]+(?![\s\S])"
    with pytest.raises(msgspec.ValidationError):
        msgspec.convert("slug\n", type=val.Slug)
