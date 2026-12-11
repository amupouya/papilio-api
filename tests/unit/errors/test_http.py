import pytest

from papilio_api import errors
from papilio_api.errors import (
    InvalidInputError,
    MethodNotAllowedError,
    NotFoundError,
    ProblemDetails,
    TooManyRequestsError,
    UnauthorizedError,
    ValidationIssue,
)
from papilio_api.responses import Error


def test_public_http_exceptions_use_canonical_error_names() -> None:
    for name in errors.__all__:
        exported = getattr(errors, name)
        if not isinstance(exported, type) or not issubclass(exported, errors.HTTPError):
            continue
        canonical_name = name if name.endswith("Error") else f"{name}Error"
        assert exported.__name__ == canonical_name
        assert getattr(errors, canonical_name) is exported


def test_not_found_has_a_standard_title_and_can_keep_an_empty_detail() -> None:
    assert ProblemDetails is Error
    error: Error = NotFoundError().to_problem()
    assert error == {
        "success": False,
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "Not Found",
    }
    assert NotFoundError("").to_problem()["detail"] == ""


def test_http_errors_preserve_machine_codes_and_protocol_headers() -> None:
    supplied = {"WWW-authenticate": "Basic", "Cache-Control": "no-store"}
    error = UnauthorizedError(
        "Sign in first.", challenge="Bearer", code="auth_required", headers=supplied
    )
    assert error.to_problem().get("code") == "auth_required"
    assert error.headers == {"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"}
    assert supplied["WWW-authenticate"] == "Basic"

    assert MethodNotAllowedError(allowed=("GET", "HEAD")).headers == {"Allow": "GET, HEAD"}
    assert TooManyRequestsError(retry_after=0).headers == {"Retry-After": "0"}
    with pytest.raises(ValueError):
        TooManyRequestsError(retry_after=-1)


def test_invalid_input_includes_only_explicit_public_details() -> None:
    issue = ValidationIssue(("body", "items", 0), "Expected a positive value.", code="positive")
    error = InvalidInputError([issue])
    assert error.status_code == 422
    assert error.to_problem().get("errors") == [
        {
            "location": ("body", "items", 0),
            "detail": "Expected a positive value.",
            "code": "positive",
        }
    ]


def test_json_envelope_details_keep_public_custom_type_and_instance() -> None:
    error = NotFoundError(
        "Order was not found.",
        problem_type="https://example.test/errors/missing-order",
        instance="/orders/42",
    )
    assert error.to_error() == {
        "code": "not_found",
        "detail": "Order was not found.",
        "type": "https://example.test/errors/missing-order",
        "instance": "/orders/42",
    }
