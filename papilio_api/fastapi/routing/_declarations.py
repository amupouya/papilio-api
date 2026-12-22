from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar, Unpack

from ._options import RouteOptions

_Handler = TypeVar("_Handler", bound=Callable[..., object])


@dataclass(frozen=True, slots=True)
class _Route:
    path: str
    methods: tuple[str, ...]
    options: RouteOptions


def declared_routes(handler: object) -> tuple[_Route, ...]:
    return getattr(handler, "__papilio_routes__", ())


def api_route(
    path: str,
    *,
    methods: list[str] | tuple[str, ...],
    **options: Unpack[RouteOptions],
) -> Callable[[_Handler], _Handler]:
    """Declare a controller method as a route with native FastAPI options."""
    methods_tuple = tuple(methods)
    definition = _Route(path, methods_tuple, options)

    def decorate(handler: _Handler) -> _Handler:
        declared = declared_routes(handler)
        setattr(handler, "__papilio_routes__", (definition, *declared))
        return handler

    return decorate


def get(path: str, **options: Unpack[RouteOptions]) -> Callable[[_Handler], _Handler]:
    """Declare a GET controller method."""
    return api_route(path, methods=("GET",), **options)


def head(path: str, **options: Unpack[RouteOptions]) -> Callable[[_Handler], _Handler]:
    """Declare a HEAD controller method."""
    return api_route(path, methods=("HEAD",), **options)


def options(path: str, **options: Unpack[RouteOptions]) -> Callable[[_Handler], _Handler]:
    """Declare an OPTIONS controller method."""
    return api_route(path, methods=("OPTIONS",), **options)


def post(path: str, **options: Unpack[RouteOptions]) -> Callable[[_Handler], _Handler]:
    """Declare a POST controller method."""
    return api_route(path, methods=("POST",), **options)


def put(path: str, **options: Unpack[RouteOptions]) -> Callable[[_Handler], _Handler]:
    """Declare a PUT controller method."""
    return api_route(path, methods=("PUT",), **options)


def patch(path: str, **options: Unpack[RouteOptions]) -> Callable[[_Handler], _Handler]:
    """Declare a PATCH controller method."""
    return api_route(path, methods=("PATCH",), **options)


def delete(path: str, **options: Unpack[RouteOptions]) -> Callable[[_Handler], _Handler]:
    """Declare a DELETE controller method."""
    return api_route(path, methods=("DELETE",), **options)


def query(
    path: str,
    **options: Unpack[RouteOptions],
) -> Callable[[_Handler], _Handler]:
    """Declare a read-only HTTP QUERY method with an optional request body."""
    options.setdefault("include_in_schema", False)
    return api_route(path, methods=("QUERY",), **options)
