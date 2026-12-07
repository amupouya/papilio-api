from typing import TypeVar

from msgspec import DecodeError
from msgspec.json import decode

from ..._http._testing import TestResponse, assert_json_response
from ...responses.msgspec import DefaultError

_Model = TypeVar("_Model")


def _assert_model(
    response: TestResponse, model: type[_Model], *, status_code: int, media_type: str
) -> _Model:
    body = assert_json_response(response, status_code=status_code, media_type=media_type)
    try:
        return decode(body, type=model)
    except DecodeError as error:
        raise AssertionError(f"Expected a {model.__name__} response.\n{error}") from error


def assert_problem(
    response: TestResponse, *, status_code: int, code: str | None = None
) -> DefaultError:
    """Assert a Papilio Problem Details response and return its typed body."""
    problem = _assert_model(
        response, DefaultError, status_code=status_code, media_type="application/problem+json"
    )
    if problem.status != status_code:
        raise AssertionError(f"Expected problem status {status_code}, got {problem.status}.")
    if code is not None and problem.code != code:
        raise AssertionError(f"Expected problem code {code!r}, got {problem.code!r}.")
    return problem


def assert_page(response: TestResponse, model: type[_Model]) -> _Model:
    """Assert a successful JSON page and decode it into the selected native model."""
    return _assert_model(response, model, status_code=200, media_type="application/json")
