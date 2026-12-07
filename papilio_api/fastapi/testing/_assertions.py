from collections.abc import Mapping
from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from ...responses.pydantic import DefaultError, Page

_Item = TypeVar("_Item")
_Meta = TypeVar("_Meta")
_Model = TypeVar("_Model", bound=BaseModel)


class _Response(Protocol):
    @property
    def status_code(self) -> int: ...

    @property
    def headers(self) -> Mapping[str, str]: ...

    @property
    def content(self) -> bytes: ...


def assert_headers(response: _Response, expected: Mapping[str, str]) -> None:
    """Assert the listed response headers and their values."""
    for name, value in expected.items():
        actual = response.headers.get(name)
        if actual != value:
            raise AssertionError(f"Expected header {name!r} to be {value!r}, got {actual!r}.")


def _assert_json(
    response: _Response, model: type[_Model], *, status_code: int, media_type: str
) -> _Model:
    if response.status_code != status_code:
        raise AssertionError(f"Expected HTTP {status_code}, got {response.status_code}.")
    actual_type = response.headers.get("Content-Type", "").partition(";")[0].strip().lower()
    if actual_type != media_type:
        raise AssertionError(f"Expected Content-Type {media_type!r}, got {actual_type!r}.")
    try:
        return model.model_validate_json(response.content, strict=True)
    except ValidationError as error:
        raise AssertionError(f"Expected a {model.__name__} response.\n{error}") from error


def assert_problem(
    response: _Response, *, status_code: int, code: str | None = None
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


def assert_page(response: _Response, model: type[Page[_Item, _Meta]]) -> Page[_Item, _Meta]:
    """Assert a successful JSON page and return the selected page model."""
    return _assert_json(response, model, status_code=200, media_type="application/json")
