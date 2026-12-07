from logging import INFO, Logger, getLogger

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ._record import RequestLog


class RequestLoggingMiddleware:
    """Record each HTTP request alongside the server's access log."""

    def __init__(self, app: ASGIApp, *, logger: Logger | None = None) -> None:
        self.app = app
        self.logger = getLogger("uvicorn.papilio.access") if logger is None else logger

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not self.logger.isEnabledFor(INFO):
            await self.app(scope, receive, send)
            return

        request = RequestLog(scope, self.logger)

        async def send_and_log(message: Message) -> None:
            await send(message)
            request.sent(message)

        try:
            await self.app(scope, receive, send_and_log)
        finally:
            request.finish()
