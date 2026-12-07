from collections.abc import Awaitable, Callable, Mapping

from papilio_api.errors import HTTPError
from papilio_api.responses.pydantic import DefaultError

from .._native import Request, RequestValidationError, Response
from ._validation import invalid_request

_HTTPError = HTTPError[Mapping[str, object] | None]
_Handler = Callable[..., Awaitable[Response]]


def problem_response(error: _HTTPError) -> Response:
    problem = error.as_pydantic(DefaultError)
    content = problem.model_dump_json(exclude_unset=True)
    return Response(
        content,
        status_code=error.status_code.value,
        headers=error.headers,
        media_type="application/problem+json",
    )


async def handle_problem(_request: Request, error: _HTTPError) -> Response:
    return problem_response(error)


async def _handle_validation(_request: Request, error: RequestValidationError) -> Response:
    problem = invalid_request(error)
    return problem_response(problem)


def problem_handlers(*, validation: bool = False) -> dict[type[Exception], _Handler]:
    """Return Problem Details handlers and optionally include request validation errors."""
    handlers: dict[type[Exception], _Handler] = {HTTPError: handle_problem}
    if validation:
        handlers[RequestValidationError] = _handle_validation
    return handlers
