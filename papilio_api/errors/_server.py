from http import HTTPStatus

from ._http import HTTPError


class InternalServerError(HTTPError):
    """The service encountered an internal error."""

    status_code = HTTPStatus.INTERNAL_SERVER_ERROR


class BadGateway(HTTPError):
    """An upstream service produced an invalid response."""

    status_code = HTTPStatus.BAD_GATEWAY


class ServiceUnavailable(HTTPError):
    """The service is temporarily unable to handle requests."""

    status_code = HTTPStatus.SERVICE_UNAVAILABLE


class GatewayTimeout(HTTPError):
    """An upstream response did not arrive in time."""

    status_code = HTTPStatus.GATEWAY_TIMEOUT
