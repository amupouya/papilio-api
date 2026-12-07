from collections.abc import Mapping, Sequence
from http import HTTPStatus

from ._http import HTTPError, with_header
from ._meta import ConflictMeta, NotFoundMeta, RateLimitMeta


class BadRequest(HTTPError[None]):
    """The request could not be understood."""

    status_code = HTTPStatus.BAD_REQUEST


class Unauthorized(HTTPError[None]):
    """Authentication is required for the resource."""

    status_code = HTTPStatus.UNAUTHORIZED

    def __init__(
        self,
        detail: str | None = None,
        *,
        challenge: str,
        code: str | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        auth_headers = with_header(headers, "WWW-Authenticate", challenge)
        super().__init__(detail, code=code, headers=auth_headers)


class Forbidden(HTTPError[None]):
    """Access to the resource was denied."""

    status_code = HTTPStatus.FORBIDDEN


class NotFound(HTTPError[NotFoundMeta]):
    """The requested resource could not be found."""

    status_code = HTTPStatus.NOT_FOUND


class MethodNotAllowed(HTTPError[None]):
    """The resource does not support the requested HTTP method."""

    status_code = HTTPStatus.METHOD_NOT_ALLOWED

    def __init__(
        self,
        detail: str | None = None,
        *,
        allowed: Sequence[str],
        code: str | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        methods = ", ".join(allowed)
        method_headers = with_header(headers, "Allow", methods)
        super().__init__(detail, code=code, headers=method_headers)


class NotAcceptable(HTTPError[None]):
    """The resource cannot produce a representation acceptable to the client."""

    status_code = HTTPStatus.NOT_ACCEPTABLE


class Conflict(HTTPError[ConflictMeta]):
    """The request conflicts with the current resource state."""

    status_code = HTTPStatus.CONFLICT


class Gone(HTTPError[None]):
    """The resource is no longer available."""

    status_code = HTTPStatus.GONE


class PreconditionFailed(HTTPError[None]):
    """A condition supplied with the request failed."""

    status_code = HTTPStatus.PRECONDITION_FAILED


class PayloadTooLarge(HTTPError[None]):
    """The request content exceeds the accepted size."""

    status_code = HTTPStatus.REQUEST_ENTITY_TOO_LARGE


class UnsupportedMediaType(HTTPError[None]):
    """The resource does not accept the request media type."""

    status_code = HTTPStatus.UNSUPPORTED_MEDIA_TYPE


class TooManyRequests(HTTPError[RateLimitMeta]):
    """The caller exceeded a request limit."""

    status_code = HTTPStatus.TOO_MANY_REQUESTS

    def __init__(
        self,
        detail: str | None = None,
        *,
        retry_after: int | None = None,
        code: str | None = None,
        headers: Mapping[str, str] | None = None,
        meta: RateLimitMeta | None = None,
    ) -> None:
        if retry_after is not None:
            if retry_after < 0:
                raise ValueError("retry_after must be non-negative.")
            seconds = str(retry_after)
            headers = with_header(headers, "Retry-After", seconds)
        super().__init__(detail, code=code, headers=headers, meta=meta)
