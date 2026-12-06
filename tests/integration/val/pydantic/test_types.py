from dataclasses import dataclass

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError

from papilio_api.val import pydantic as val


@dataclass
class Data:
    page_size: val.PerPage
    report_ids: val.Ids


class Model(BaseModel):
    page_size: val.PerPage
    report_ids: val.Ids


def test_pydantic_validates_models_and_dataclasses() -> None:
    data = {"page_size": 100, "report_ids": [2**63 - 1]}
    adapter = TypeAdapter(Data)
    assert Model.model_validate(data).page_size == 100
    assert adapter.validate_python(data) == Data(page_size=100, report_ids=[2**63 - 1])

    invalid_inputs: list[dict[str, int | list[int]]] = [
        {"page_size": 101, "report_ids": [1]},
        {"page_size": 1, "report_ids": []},
        {"page_size": 1, "report_ids": [0]},
    ]
    for invalid in invalid_inputs:
        with pytest.raises(ValidationError):
            Model.model_validate(invalid)
        with pytest.raises(ValidationError):
            adapter.validate_python(invalid)


def test_pydantic_schema_and_unsigned_64_bit_values() -> None:
    assert TypeAdapter(val.Int).json_schema()["minimum"] == -(2**31)
    assert TypeAdapter(val.UInt64).validate_python(2**64 - 1) == 2**64 - 1
    slug = TypeAdapter(val.Slug)
    assert slug.json_schema()["pattern"] == r"^[a-z0-9-]+$"
    with pytest.raises(ValidationError):
        slug.validate_python("slug\n")
