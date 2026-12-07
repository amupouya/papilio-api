from datetime import UTC, datetime
from logging import Logger
from time import perf_counter
from uuid import uuid4

from starlette.types import Message, Scope

from ..._native import APIRoute


class RequestLog:
    """Track and write the timing record for one HTTP response."""

    def __init__(self, scope: Scope, logger: Logger) -> None:
        self._scope = scope
        self._logger = logger
        self._started = perf_counter()
        self._received_at = datetime.now(UTC)
        self._status: int | None = None
        self._expects_trailers = False
        self._written = False

    def sent(self, message: Message) -> None:
        match message["type"]:
            case "http.response.start":
                self._status = message["status"]
                self._expects_trailers = message.get("trailers", False)
            case "http.response.body" | "http.response.zerocopysend":
                if not self._expects_trailers and not message.get("more_body", False):
                    self.finish(complete=True)
            case "http.response.trailers":
                if not message.get("more_trailers", False):
                    self.finish(complete=True)
            case "http.response.pathsend":
                self.finish(complete=True)
            case _:
                return

    def finish(self, *, complete: bool = False) -> None:
        if self._written:
            return
        self._written = True

        duration_ms = (perf_counter() - self._started) * 1000
        finished_at = datetime.now(UTC)
        route = self._scope.get("route")
        request_id: object = self._scope.get("state", {}).get("request_id")
        fields = {
            "method": self._scope["method"],
            "route": route.path_format if isinstance(route, APIRoute) else "-",
            "status": self._status,
            "received_at": self._received_at.isoformat(timespec="milliseconds"),
            "finished_at": finished_at.isoformat(timespec="milliseconds"),
            "duration_ms": duration_ms,
            "response_complete": complete,
            "request_id": request_id if isinstance(request_id, str) else uuid4().hex,
        }
        self._logger.info(
            "Papilio %(method)s %(route)s status=%(status)s duration=%(duration_ms).2fms "
            "received=%(received_at)s finished=%(finished_at)s complete=%(response_complete)s "
            "request_id=%(request_id)s",
            fields,
            extra=fields,
        )
