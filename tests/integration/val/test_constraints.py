from dataclasses import dataclass

import msgspec
import pytest
from pydantic import BaseModel, TypeAdapter
from pydantic import ValidationError as PydanticValidationError

from papilio_api import val
from papilio_api.val import msgspec as msgspec_val
from papilio_api.val import pydantic as pydantic_val


@dataclass
class Data:
    page_size: val.PerPage
    report_ids: val.Ids


class Model(BaseModel):
    page_size: val.PerPage
    report_ids: val.Ids


class Struct(msgspec.Struct):
    page_size: val.PerPage
    report_ids: val.Ids


def test_native_engines_enforce_common_bounds_on_models_and_dataclasses() -> None:
    data = {"page_size": 100, "report_ids": [2**63 - 1]}
    adapter = TypeAdapter(Data)
    expected = Data(page_size=100, report_ids=[2**63 - 1])

    assert Model.model_validate(data).page_size == 100
    assert msgspec.convert(data, type=Struct).report_ids == [2**63 - 1]
    assert adapter.validate_python(data) == expected
    assert msgspec.convert(data, type=Data) == expected

    invalid_inputs: list[dict[str, int | list[int]]] = [
        {"page_size": 101, "report_ids": [1]},
        {"page_size": 1, "report_ids": []},
        {"page_size": 1, "report_ids": [0]},
    ]
    for invalid in invalid_inputs:
        with pytest.raises(PydanticValidationError):
            Model.model_validate(invalid)
        with pytest.raises(msgspec.ValidationError):
            msgspec.convert(invalid, type=Struct)
        with pytest.raises(PydanticValidationError):
            adapter.validate_python(invalid)
        with pytest.raises(msgspec.ValidationError):
            msgspec.convert(invalid, type=Data)


def test_native_schemas_expose_the_bounds_and_engine_specific_patterns() -> None:
    int_adapter = TypeAdapter(val.Int)
    msgspec_int = msgspec.json.schema(val.Int)
    assert int_adapter.json_schema()["minimum"] == -(2**31)
    assert msgspec_int["maximum"] == 2**31 - 1

    slug = TypeAdapter(pydantic_val.Slug)
    msgspec_slug = msgspec.json.schema(msgspec_val.Slug)
    assert slug.json_schema()["pattern"] == r"^[a-z0-9-]+$"
    assert msgspec_slug["pattern"] == r"^[a-z0-9-]+(?![\s\S])"
    for invalid in ("Mixed Case", "slug\n"):
        with pytest.raises(PydanticValidationError):
            slug.validate_python(invalid)
        with pytest.raises(msgspec.ValidationError):
            msgspec.convert(invalid, type=msgspec_val.Slug)

    assert TypeAdapter(pydantic_val.UInt64).validate_python(2**64 - 1) == 2**64 - 1
