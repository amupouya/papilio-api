import re
from collections.abc import Callable, Coroutine
from datetime import UTC, datetime
from email.utils import format_datetime

from .._native import APIRoute, Request, Response

_INVALID_LINK_CHAR = re.compile(r'[^\x21-\x7e]|[<>"\\]')


def deprecated_route(
    *,
    since: datetime,
    sunset: datetime | None = None,
    migration_url: str | None = None,
    base: type[APIRoute] = APIRoute,
) -> type[APIRoute]:
    """Prepare a route class that adds lifecycle headers to its responses."""
    if since.utcoffset() is None:
        raise ValueError("since must include a timezone.")
    since_utc = since.astimezone(UTC)
    timestamp = int(since_utc.replace(microsecond=0).timestamp())
    headers = {"Deprecation": f"@{timestamp}"}

    if sunset is not None:
        if sunset.utcoffset() is None:
            raise ValueError("sunset must include a timezone.")
        sunset_utc = sunset.astimezone(UTC)
        if sunset_utc < since_utc:
            raise ValueError("sunset must be on or after since.")
        headers["Sunset"] = format_datetime(sunset_utc, usegmt=True)

    migration_link = None
    if migration_url is not None:
        if not migration_url or _INVALID_LINK_CHAR.search(migration_url):
            raise ValueError("migration_url must be a non-empty ASCII URI reference.")
        migration_link = f'<{migration_url}>; rel="deprecation"'

    class DeprecatedRoute(base):
        def get_route_handler(self) -> Callable[[Request], Coroutine[object, object, Response]]:
            handle = super().get_route_handler()

            async def wrapped(request: Request) -> Response:
                response = await handle(request)
                response.headers.update(headers)
                if migration_link is not None:
                    response.headers.append("Link", migration_link)
                return response

            return wrapped

    return DeprecatedRoute
