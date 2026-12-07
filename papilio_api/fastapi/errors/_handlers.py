from collections.abc import Awaitable, Callable, Mapping

from papilio_api.errors import HTTPError
from papilio_api.responses.pydantic import DefaultError

from .._native import Request, Response

_HTTPError = HTTPError[Mapping[str, object] | None]


def problem_response(error: _HTTPError) -> Response:
    problem = error.as_pydantic(DefaultError)
    content = problem.model_dump_json(exclude_unset=True)
    return Response(
        content,
        status_code=error.status_code.value,
        headers=error.headers,
        media_type="application/problem+json",
    )


async def _problem_response(_request: Request, error: _HTTPError) -> Response:
    return problem_response(error)


def problem_handlers() -> dict[
    type[Exception], Callable[[Request, _HTTPError], Awaitable[Response]]
]:
    """Return an independent set of handlers for FastAPI's exception_handlers option."""
    return {HTTPError: _problem_response}
