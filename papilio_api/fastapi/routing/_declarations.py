from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, TypeVar, Unpack

from ._options import RouteOptions

if TYPE_CHECKING:
    from papilio_api.ratelimit import Rule

_Handler = TypeVar("_Handler", bound=Callable[..., object])


@dataclass(frozen=True, slots=True)
class _Route:
    path: str
    methods: tuple[str, ...]
    rate_limit: str | Rule | None
    options: RouteOptions


def declared_routes(handler: object) -> tuple[_Route, ...]:
    return getattr(handler, "__papilio_routes__", ())


def api_route(
    path: str,
    *,
    methods: list[str] | tuple[str, ...],
    rate_limit: str | Rule | None = None,
    **options: Unpack[RouteOptions],
) -> Callable[[_Handler], _Handler]:
    """Declare a controller method as a route with native FastAPI options."""
    methods_tuple = tuple(methods)
    definition = _Route(path, methods_tuple, rate_limit, options)

    def decorate(handler: _Handler) -> _Handler:
        declared = declared_routes(handler)
        setattr(handler, "__papilio_routes__", (definition, *declared))
        return handler

    return decorate


def get(
    path: str, *, rate_limit: str | Rule | None = None, **options: Unpack[RouteOptions]
) -> Callable[[_Handler], _Handler]:
    """Declare a GET controller method."""
    return api_route(path, methods=("GET",), rate_limit=rate_limit, **options)


def head(
    path: str, *, rate_limit: str | Rule | None = None, **options: Unpack[RouteOptions]
) -> Callable[[_Handler], _Handler]:
    """Declare a HEAD controller method."""
    return api_route(path, methods=("HEAD",), rate_limit=rate_limit, **options)


def options(
    path: str, *, rate_limit: str | Rule | None = None, **options: Unpack[RouteOptions]
) -> Callable[[_Handler], _Handler]:
    """Declare an OPTIONS controller method."""
    return api_route(path, methods=("OPTIONS",), rate_limit=rate_limit, **options)


def post(
    path: str, *, rate_limit: str | Rule | None = None, **options: Unpack[RouteOptions]
) -> Callable[[_Handler], _Handler]:
    """Declare a POST controller method."""
    return api_route(path, methods=("POST",), rate_limit=rate_limit, **options)


def put(
    path: str, *, rate_limit: str | Rule | None = None, **options: Unpack[RouteOptions]
) -> Callable[[_Handler], _Handler]:
    """Declare a PUT controller method."""
    return api_route(path, methods=("PUT",), rate_limit=rate_limit, **options)


def patch(
    path: str, *, rate_limit: str | Rule | None = None, **options: Unpack[RouteOptions]
) -> Callable[[_Handler], _Handler]:
    """Declare a PATCH controller method."""
    return api_route(path, methods=("PATCH",), rate_limit=rate_limit, **options)


def delete(
    path: str, *, rate_limit: str | Rule | None = None, **options: Unpack[RouteOptions]
) -> Callable[[_Handler], _Handler]:
    """Declare a DELETE controller method."""
    return api_route(path, methods=("DELETE",), rate_limit=rate_limit, **options)


def query(
    path: str,
    *,
    rate_limit: str | Rule | None = None,
    **options: Unpack[RouteOptions],
) -> Callable[[_Handler], _Handler]:
    """Declare a read-only HTTP QUERY method with an optional request body."""
    options.setdefault("include_in_schema", False)
    return api_route(path, methods=("QUERY",), rate_limit=rate_limit, **options)
