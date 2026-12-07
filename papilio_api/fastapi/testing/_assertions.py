from typing import TypeVar

from pydantic import BaseModel, ValidationError

from ..._http._testing import TestResponse, assert_json_response
from ...responses.pydantic import DefaultError, Page

_Item = TypeVar("_Item")
_Meta = TypeVar("_Meta")
_Model = TypeVar("_Model", bound=BaseModel)


def _assert_json(
    response: TestResponse, model: type[_Model], *, status_code: int, media_type: str
) -> _Model:
    body = assert_json_response(response, status_code=status_code, media_type=media_type)
    try:
        return model.model_validate_json(body, strict=True)
    except ValidationError as error:
        raise AssertionError(f"Expected a {model.__name__} response.\n{error}") from error


def assert_problem(
    response: TestResponse, *, status_code: int, code: str | None = None
) -> DefaultError:
    """Assert a Papilio Problem Details response and return its typed body."""
    problem = _assert_json(
        response, DefaultError, status_code=status_code, media_type="application/problem+json"
    )
    if problem.status != status_code:
        raise AssertionError(f"Expected problem status {status_code}, got {problem.status}.")
    if code is not None and problem.code != code:
        raise AssertionError(f"Expected problem code {code!r}, got {problem.code!r}.")
    return problem


def assert_page(response: TestResponse, model: type[Page[_Item, _Meta]]) -> Page[_Item, _Meta]:
    """Assert a successful JSON page and return the selected page model."""
    return _assert_json(response, model, status_code=200, media_type="application/json")
