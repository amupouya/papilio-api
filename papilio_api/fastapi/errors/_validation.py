from collections.abc import Sequence
from typing import TypedDict

from papilio_api.errors import InvalidInputError, ValidationIssue

from .._native import RequestValidationError


class _ValidationError(TypedDict):
    type: str
    loc: Sequence[str | int]
    msg: str


def invalid_request(error: RequestValidationError) -> InvalidInputError:
    errors: Sequence[_ValidationError] = error.errors()
    issues = [
        ValidationIssue(location=tuple(item["loc"]), detail=item["msg"], code=item["type"])
        for item in errors
    ]
    return InvalidInputError(issues, "One or more request fields are invalid.")
