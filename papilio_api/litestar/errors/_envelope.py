from collections.abc import Callable, Mapping
from logging import getLogger
from typing import Protocol

from litestar.datastructures import State
from litestar.exceptions import HTTPException as NativeHTTPException
from litestar.exceptions import ValidationException

from papilio_api.errors import HTTPError
from papilio_api.errors._envelope import native_failure
from papilio_api.responses import Failure

from .._native import Request, Response
from ._validation import validation_issues

_Request = Request[object, object, State]
_HTTPError = HTTPError[Mapping[str, object] | None]
_Handler = (
    Callable[[_Request, _HTTPError], Response[Failure]]
    | Callable[[_Request, NativeHTTPException], Response[Failure | None]]
    | Callable[[_Request, ValidationException], Response[Failure]]
    | Callable[[_Request, Exception], Response[Failure]]
)
_logger = getLogger(__name__)


class _HasHandlers(Protocol):
    @property
    def exception_handlers(self) -> Mapping[int | type[Exception], object]: ...


def uses_error_handlers(app: _HasHandlers) -> bool:
    return app.exception_handlers.get(HTTPError) is handle_error


def error_body(error: _HTTPError) -> Failure:
    return {"success": False, "error": error.to_error()}


def handle_error(_request: _Request, error: _HTTPError) -> Response[Failure]:
    body = error_body(error)
    return Response(body, status_code=error.status_code.value, headers=error.headers)


def _handle_http(_request: _Request, error: NativeHTTPException) -> Response[Failure | None]:
    if not 400 <= error.status_code < 600:
        return Response(None, status_code=error.status_code, headers=error.headers)

    body = native_failure(error.status_code, error.detail)
    if error.status_code < 500 and error.extra is not None:
        body["error"]["meta"] = {"extra": error.extra}
    return Response(body, status_code=error.status_code, headers=error.headers)


def _handle_validation(_request: _Request, error: ValidationException) -> Response[Failure]:
    body: Failure = {
        "success": False,
        "error": {"code": "invalid_input", "detail": "One or more request fields are invalid."},
    }
    body["error"]["issues"] = (
        validation_issues(error.extra) if isinstance(error.extra, list) else []
    )
    return Response(body, status_code=error.status_code, headers=error.headers)


def _handle_unexpected(request: _Request, error: Exception) -> Response[Failure]:
    _logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=error)
    body = native_failure(500)
    return Response(body, status_code=500)


def error_handlers() -> dict[int | type[Exception], _Handler]:
    """Render application, validation and native HTTP failures in the JSON envelope."""
    return {
        HTTPError: handle_error,
        NativeHTTPException: _handle_http,
        ValidationException: _handle_validation,
        Exception: _handle_unexpected,
    }
