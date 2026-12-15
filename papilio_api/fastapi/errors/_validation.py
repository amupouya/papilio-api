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
    issues: list[ValidationIssue] = []
    for item in errors:
        location = tuple(item["loc"])
        issue = ValidationIssue(location=location, detail=item["msg"], code=item["type"])
        issues.append(issue)
    return InvalidInputError(issues, "One or more request fields are invalid.")
