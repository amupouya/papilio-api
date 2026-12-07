from collections.abc import Callable, Coroutine
from datetime import datetime

from ..._http._deprecation import deprecation_headers
from .._native import APIRoute, Request, Response


def deprecated_route(
    *,
    since: datetime,
    sunset: datetime | None = None,
    migration_url: str | None = None,
    base: type[APIRoute] = APIRoute,
) -> type[APIRoute]:
    """Prepare a route class that adds lifecycle headers to its responses."""
    headers = deprecation_headers(since=since, sunset=sunset, migration_url=migration_url)
    migration_link = headers.pop("Link", None)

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
