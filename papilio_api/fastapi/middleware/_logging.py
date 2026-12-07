from dataclasses import dataclass, field
from datetime import UTC, datetime
from logging import Logger
from time import perf_counter
from uuid import uuid4


@dataclass(slots=True)
class RequestLog:
    """The timing and correlation fields for one request."""

    started: float = field(default_factory=perf_counter)
    received_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    request_id: str = field(default_factory=lambda: uuid4().hex)

    def write(
        self, logger: Logger, *, method: str, route: str, status: int | None, complete: bool
    ) -> None:
        duration_ms = (perf_counter() - self.started) * 1000
        finished_at = datetime.now(UTC)
        fields = {
            "method": method,
            "route": route,
            "status": status,
            "received_at": self.received_at.isoformat(timespec="milliseconds"),
            "finished_at": finished_at.isoformat(timespec="milliseconds"),
            "duration_ms": duration_ms,
            "response_complete": complete,
            "request_id": self.request_id,
        }
        logger.info(
            "Papilio %(method)s %(route)s status=%(status)s duration=%(duration_ms).2fms "
            "received=%(received_at)s finished=%(finished_at)s complete=%(response_complete)s "
            "request_id=%(request_id)s",
            fields,
            extra=fields,
        )
