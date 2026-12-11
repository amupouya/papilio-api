from collections.abc import Mapping

from fastapi.exception_handlers import http_exception_handler
from pydantic_core import to_json
from starlette.exceptions import HTTPException as NativeHTTPException

from papilio_api.errors import HTTPError
from papilio_api.errors._envelope import native_failure
from papilio_api.responses import Failure

from .._native import ExceptionHandlers, Request, RequestValidationError, Response
from ._validation import invalid_request

_HTTPError = HTTPError[Mapping[str, object] | None]


def _response(body: Failure, status: int, headers: Mapping[str, str] | None = None) -> Response:
    content = to_json(body)
    return Response(content, status_code=status, headers=headers, media_type="application/json")


def error_response(error: _HTTPError) -> Response:
    body: Failure = {"success": False, "error": error.to_error()}
    return _response(body, error.status_code.value, error.headers)


async def handle_error(_request: Request, error: _HTTPError) -> Response:
    return error_response(error)


async def _handle_http(request: Request, error: NativeHTTPException) -> Response:
    if not 400 <= error.status_code < 600:
        response = await http_exception_handler(request, error)
        return response

    body = native_failure(error.status_code, error.detail)
    return _response(body, error.status_code, error.headers)


async def _handle_validation(_request: Request, error: RequestValidationError) -> Response:
    invalid = invalid_request(error)
    return error_response(invalid)


async def _handle_unexpected(_request: Request, _error: Exception) -> Response:
    # Starlette re-raises after sending the response so the server can log the traceback.
    body = native_failure(500)
    return _response(body, 500)


def error_handlers() -> ExceptionHandlers:
    """Render application, validation and native HTTP failures in the JSON envelope."""
    return {
        HTTPError: handle_error,
        NativeHTTPException: _handle_http,
        RequestValidationError: _handle_validation,
        Exception: _handle_unexpected,
    }
