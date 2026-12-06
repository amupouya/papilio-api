from collections.abc import Mapping
from http import HTTPStatus
from typing import ClassVar, NotRequired, TypedDict


class ValidationIssueDetails(TypedDict):
    """Public location and message for one failed input rule."""

    location: tuple[str | int, ...]
    detail: str
    code: NotRequired[str]


class ProblemDetails(TypedDict):
    """HTTP error representation and optional Papilio extensions."""

    type: str
    title: str
    status: int
    detail: str
    instance: NotRequired[str]
    code: NotRequired[str]
    errors: NotRequired[list[ValidationIssueDetails]]


class HTTPError(Exception):
    """An explicit HTTP error with a detail safe to send to the caller."""

    status_code: ClassVar[HTTPStatus] = HTTPStatus.INTERNAL_SERVER_ERROR

    def __init__(
        self,
        detail: str | None = None,
        *,
        code: str | None = None,
        problem_type: str = "about:blank",
        instance: str | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self.detail = self.status_code.phrase if detail is None else detail
        self.code = code
        self.problem_type = problem_type
        self.instance = instance
        self.headers = headers
        super().__init__(self.detail)

    def to_problem(self) -> ProblemDetails:
        """Return the RFC 9457 representation of this error."""
        problem: ProblemDetails = {
            "type": self.problem_type,
            "title": self.status_code.phrase,
            "status": self.status_code.value,
            "detail": self.detail,
        }
        if self.code is not None:
            problem["code"] = self.code
        if self.instance is not None:
            problem["instance"] = self.instance
        return problem


def with_header(headers: Mapping[str, str] | None, name: str, value: str) -> dict[str, str]:
    normalized = name.lower()
    result = {key: value for key, value in (headers or {}).items() if key.lower() != normalized}
    result[name] = value
    return result
