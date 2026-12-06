from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

_Handler = TypeVar("_Handler", bound=Callable[..., object])


@dataclass(frozen=True, slots=True)
class _Route:
    path: str
    methods: tuple[str, ...]
    options: dict[str, Any]


def declared_routes(handler: object) -> tuple[_Route, ...]:
    return getattr(handler, "__papilio_routes__", ())


def api_route(
    path: str, *, methods: list[str] | tuple[str, ...], **options: Any
) -> Callable[[_Handler], _Handler]:
    """Declare a controller method as a route with native FastAPI options."""
    definition = _Route(path, tuple(methods), options)

    def decorate(handler: _Handler) -> _Handler:
        declared = declared_routes(handler)
        setattr(handler, "__papilio_routes__", (definition, *declared))
        return handler

    return decorate


def get(path: str, **options: Any) -> Callable[[_Handler], _Handler]:
    """Declare a GET controller method."""
    return api_route(path, methods=("GET",), **options)


def post(path: str, **options: Any) -> Callable[[_Handler], _Handler]:
    """Declare a POST controller method."""
    return api_route(path, methods=("POST",), **options)


def query(
    path: str, *, include_in_schema: bool = False, **options: Any
) -> Callable[[_Handler], _Handler]:
    """Declare a read-only HTTP QUERY method with an optional request body."""
    return api_route(path, methods=("QUERY",), include_in_schema=include_in_schema, **options)
