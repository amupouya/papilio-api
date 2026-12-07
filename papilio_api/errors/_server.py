from http import HTTPStatus

from ._http import HTTPError


class InternalServerError(HTTPError[None]):
    """The service encountered an internal error."""

    status_code = HTTPStatus.INTERNAL_SERVER_ERROR


class BadGatewayError(HTTPError[None]):
    """An upstream service produced an invalid response."""

    status_code = HTTPStatus.BAD_GATEWAY


class ServiceUnavailableError(HTTPError[None]):
    """The service is temporarily unable to handle requests."""

    status_code = HTTPStatus.SERVICE_UNAVAILABLE


class GatewayTimeoutError(HTTPError[None]):
    """An upstream response did not arrive in time."""

    status_code = HTTPStatus.GATEWAY_TIMEOUT
