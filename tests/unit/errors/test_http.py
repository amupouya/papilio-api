import pytest

from papilio_api.errors import (
    InvalidInput,
    MethodNotAllowed,
    NotFound,
    ProblemDetails,
    TooManyRequests,
    Unauthorized,
    ValidationIssue,
)
from papilio_api.responses import Error


def test_not_found_has_a_standard_title_and_can_keep_an_empty_detail() -> None:
    assert ProblemDetails is Error
    error: Error = NotFound().to_problem()
    assert error == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "Not Found",
    }
    assert NotFound("").to_problem()["detail"] == ""


def test_http_errors_preserve_machine_codes_and_protocol_headers() -> None:
    supplied = {"WWW-authenticate": "Basic", "Cache-Control": "no-store"}
    error = Unauthorized(
        "Sign in first.", challenge="Bearer", code="auth_required", headers=supplied
    )
    assert error.to_problem().get("code") == "auth_required"
    assert error.headers == {"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"}
    assert supplied["WWW-authenticate"] == "Basic"

    assert MethodNotAllowed(allowed=("GET", "HEAD")).headers == {"Allow": "GET, HEAD"}
    assert TooManyRequests(retry_after=0).headers == {"Retry-After": "0"}
    with pytest.raises(ValueError):
        TooManyRequests(retry_after=-1)


def test_invalid_input_includes_only_explicit_public_details() -> None:
    issue = ValidationIssue(("body", "items", 0), "Expected a positive value.", code="positive")
    error = InvalidInput([issue])
    assert error.status_code == 422
    assert error.to_problem().get("errors") == [
        {
            "location": ("body", "items", 0),
            "detail": "Expected a positive value.",
            "code": "positive",
        }
    ]
