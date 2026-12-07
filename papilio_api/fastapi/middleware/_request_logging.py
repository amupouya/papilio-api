from logging import INFO, Logger, getLogger

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .._native import APIRoute
from ._logging import RequestLog


class RequestLoggingMiddleware:
    """Record each HTTP request alongside the server's access log."""

    def __init__(self, app: ASGIApp, *, logger: Logger | None = None) -> None:
        self.app = app
        self.logger = getLogger("uvicorn.papilio.access") if logger is None else logger

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not self.logger.isEnabledFor(INFO):
            await self.app(scope, receive, send)
            return

        request = RequestLog()
        status: int | None = None
        complete = False
        expects_trailers = False

        def log_request() -> None:
            route = scope.get("route")
            path = route.path_format if isinstance(route, APIRoute) else "-"
            request.write(
                self.logger, method=scope["method"], route=path, status=status, complete=complete
            )

        async def send_and_log(message: Message) -> None:
            nonlocal status, complete, expects_trailers
            await send(message)
            kind = message["type"]
            if kind == "http.response.start":
                status = message["status"]
                expects_trailers = message.get("trailers", False)
            elif not complete and (
                kind == "http.response.pathsend"
                or (kind == "http.response.trailers" and not message.get("more_trailers", False))
                or (
                    kind in {"http.response.body", "http.response.zerocopysend"}
                    and not expects_trailers
                    and not message.get("more_body", False)
                )
            ):
                complete = True
                log_request()

        try:
            await self.app(scope, receive, send_and_log)
        finally:
            if not complete:
                log_request()
