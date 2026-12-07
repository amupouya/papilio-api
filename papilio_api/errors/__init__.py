from ..responses import Error as ProblemDetails
from ._client import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    GoneError,
    MethodNotAllowedError,
    NotAcceptableError,
    NotFoundError,
    PayloadTooLargeError,
    PreconditionFailedError,
    TooManyRequestsError,
    UnauthorizedError,
    UnsupportedMediaTypeError,
)
from ._http import HTTPError
from ._meta import ConflictMeta, NotFoundMeta, RateLimitMeta
from ._server import (
    BadGatewayError,
    GatewayTimeoutError,
    InternalServerError,
    ServiceUnavailableError,
)
from ._validation import InvalidInputError, ValidationIssue

BadGateway = BadGatewayError
BadRequest = BadRequestError
Conflict = ConflictError
Forbidden = ForbiddenError
GatewayTimeout = GatewayTimeoutError
Gone = GoneError
InvalidInput = InvalidInputError
MethodNotAllowed = MethodNotAllowedError
NotAcceptable = NotAcceptableError
NotFound = NotFoundError
PayloadTooLarge = PayloadTooLargeError
PreconditionFailed = PreconditionFailedError
ServiceUnavailable = ServiceUnavailableError
TooManyRequests = TooManyRequestsError
Unauthorized = UnauthorizedError
UnsupportedMediaType = UnsupportedMediaTypeError

__all__ = [
    "BadGatewayError",
    "BadRequestError",
    "ConflictError",
    "ConflictMeta",
    "ForbiddenError",
    "GatewayTimeoutError",
    "GoneError",
    "HTTPError",
    "InternalServerError",
    "InvalidInputError",
    "MethodNotAllowedError",
    "NotAcceptableError",
    "NotFoundError",
    "NotFoundMeta",
    "PayloadTooLargeError",
    "PreconditionFailedError",
    "ProblemDetails",
    "RateLimitMeta",
    "ServiceUnavailableError",
    "TooManyRequestsError",
    "UnauthorizedError",
    "UnsupportedMediaTypeError",
    "ValidationIssue",
    # Compatibility imports.
    "BadGateway",
    "BadRequest",
    "Conflict",
    "Forbidden",
    "GatewayTimeout",
    "Gone",
    "InvalidInput",
    "MethodNotAllowed",
    "NotAcceptable",
    "NotFound",
    "PayloadTooLarge",
    "PreconditionFailed",
    "ServiceUnavailable",
    "TooManyRequests",
    "Unauthorized",
    "UnsupportedMediaType",
]
