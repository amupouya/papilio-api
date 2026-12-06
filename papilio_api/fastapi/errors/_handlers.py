from collections.abc import Awaitable, Callable

from papilio_api.errors import HTTPError

from .._native import JSONResponse, Request


async def _problem_response(_request: Request, error: HTTPError) -> JSONResponse:
    problem = error.to_problem()
    return JSONResponse(
        problem,
        status_code=error.status_code.value,
        headers=error.headers,
        media_type="application/problem+json",
    )


def problem_handlers() -> dict[
    type[Exception], Callable[[Request, HTTPError], Awaitable[JSONResponse]]
]:
    """Return an independent set of handlers for FastAPI's exception_handlers option."""
    return {HTTPError: _problem_response}
