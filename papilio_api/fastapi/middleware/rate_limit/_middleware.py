from starlette.types import ASGIApp, Receive, Scope, Send

from papilio_api.errors import TooManyRequestsError

from ..._native import Request
from ...errors._handlers import problem_response
from ._policy import RateLimit


class RateLimitMiddleware:
    """Apply one rate limit to the HTTP requests reaching the app."""

    def __init__(self, app: ASGIApp, *, limit: RateLimit) -> None:
        self.app = app
        self.limit = limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            request = Request(scope)
            try:
                await self.limit(request)
            except TooManyRequestsError as error:
                response = problem_response(error)
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)
