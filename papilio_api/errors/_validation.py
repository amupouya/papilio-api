from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from http import HTTPStatus

from ..responses import Error, ErrorDetail
from ..responses._internal.problem import ValidationIssueDetails
from ._http import HTTPError


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """A field location and a message suitable for an API consumer."""

    location: tuple[str | int, ...]
    detail: str
    code: str | None = None

    def to_details(self) -> ValidationIssueDetails:
        details: ValidationIssueDetails = {"location": self.location, "detail": self.detail}
        if self.code is not None:
            details["code"] = self.code
        return details


class InvalidInputError(HTTPError[None]):
    """The request content could be read but fails application validation."""

    status_code = HTTPStatus.UNPROCESSABLE_ENTITY

    def __init__(
        self,
        issues: Sequence[ValidationIssue],
        detail: str | None = None,
        *,
        code: str | None = "invalid_input",
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self.issues = tuple(issues)
        super().__init__(detail, code=code, headers=headers)

    def to_problem(self) -> Error:
        problem = super().to_problem()
        problem["errors"] = [issue.to_details() for issue in self.issues]
        return problem

    def to_error(self) -> ErrorDetail:
        error = super().to_error()
        error["issues"] = [issue.to_details() for issue in self.issues]
        return error
