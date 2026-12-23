from dataclasses import asdict
from typing import ClassVar

import msgspec
from pydantic import BaseModel

from papilio_api.errors import ConflictError, InvalidInputError, ValidationIssue
from papilio_api.responses import Error, ItemError, item_errors
from papilio_api.responses import dataclass as dataclass_models
from papilio_api.responses import msgspec as msgspec_models
from papilio_api.responses import pydantic as pydantic_models


class ConflictBodyMeta(BaseModel):
    fields: list[str]


class ConflictStructMeta(msgspec.Struct):
    fields: list[str]


TypedProblem = pydantic_models.Error[ConflictBodyMeta]
TypedStruct = msgspec_models.Error[ConflictStructMeta]


class ExtendedProblem(Error):
    request_id: str


class ExtendedConflict(ConflictError):
    def to_problem(self) -> ExtendedProblem:
        problem = super().to_problem()
        return {**problem, "request_id": "example"}


def test_response_models_encode_the_same_page() -> None:
    data = [1, 2]
    meta = {"total": 3}
    dataclass_page = dataclass_models.Page(data=data, meta=meta)
    pydantic_page = pydantic_models.Page(data=data, meta=meta)
    msgspec_page = msgspec_models.Page(data=data, meta=meta)

    expected = {"data": [1, 2], "meta": {"total": 3}, "success": True}
    assert asdict(dataclass_page) == expected
    assert pydantic_page.model_dump(mode="json") == expected
    assert msgspec.json.decode(msgspec.json.encode(msgspec_page)) == expected


def test_error_conversions_keep_public_metadata_and_the_selected_type() -> None:
    exc = ConflictError("Slug already exists.", code="slug_conflict", meta={"fields": ["slug"]})
    expected = exc.to_problem()

    assert exc.as_dataclass().success is False
    assert exc.as_dataclass().meta == {"fields": ["slug"]}
    assert exc.as_pydantic().model_dump(mode="json", exclude_unset=True) == expected
    assert msgspec.json.decode(msgspec.json.encode(exc.as_msgspec())) == expected

    native = exc.as_pydantic(TypedProblem)
    assert native.meta is not None
    assert native.meta.fields == ["slug"]
    encoded = exc.as_msgspec(TypedStruct)
    assert isinstance(encoded.meta, ConflictStructMeta)
    assert encoded.meta.fields == ["slug"]


def test_error_conversions_leave_absent_members_out_of_json() -> None:
    issue = ValidationIssue(("body", "items", 0), "Expected a positive value.")
    exc = InvalidInputError([issue])
    expected = {
        "success": False,
        "type": "about:blank",
        "title": exc.status_code.phrase,
        "status": 422,
        "detail": exc.detail,
        "code": "invalid_input",
        "errors": [{"location": ["body", "items", 0], "detail": "Expected a positive value."}],
    }
    assert exc.as_dataclass().meta is None
    assert exc.as_pydantic().model_dump(mode="json", exclude_unset=True) == expected
    assert msgspec.json.decode(msgspec.json.encode(exc.as_msgspec())) == expected


def test_pydantic_keeps_public_extensions_from_custom_exceptions() -> None:
    exc = ExtendedConflict()
    assert exc.as_pydantic().model_dump(mode="json", exclude_unset=True) == exc.to_problem()


def test_native_response_models_encode_partial_results() -> None:
    issue = ItemError(("body", "items", 1), "not_found", "Item was not found.")
    dataclass_result = dataclass_models.PartialResult(data=[42], errors=[issue])
    pydantic_result = pydantic_models.PartialResult(data=[42], errors=[issue])
    msgspec_result = msgspec_models.PartialResult(data=[42], errors=[issue])

    expected = {
        "success": True,
        "data": [42],
        "errors": [
            {"location": ["body", "items", 1], "code": "not_found", "detail": "Item was not found."}
        ],
    }
    assert msgspec.json.decode(msgspec.json.encode(dataclass_result)) == expected
    assert pydantic_result.model_dump(mode="json") == expected
    assert msgspec.json.decode(msgspec.json.encode(msgspec_result)) == expected


def test_machine_readable_errors_need_no_display_text() -> None:
    item = ItemError(("body", "items", 0), "unavailable")
    result = pydantic_models.PartialResult(data=[2], errors=[item])
    details = result.model_dump(mode="json")["errors"]
    assert details == [{"location": ["body", "items", 0], "code": "unavailable"}]
    error = InvalidInputError.from_items([item], code="none_available")
    assert error.to_error()["code"] == "none_available"
    assert error.to_problem().get("errors") == [
        {"location": ("body", "items", 0), "code": "unavailable"}
    ]


def test_indexed_errors_preserve_unindexed_and_nested_locations() -> None:
    class Issue:
        code: ClassVar[str] = "missing"

        def __init__(self, index: int | None) -> None:
            self.index = index

    errors = item_errors([Issue(0), Issue(None)], "body", "items", suffix=("value",))
    assert errors == [
        ItemError(("body", "items", 0, "value"), "missing"),
        ItemError(("body", "items"), "missing"),
    ]
