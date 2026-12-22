from collections.abc import Callable, Sequence
from typing import TypeVar, Unpack

from papilio_api.ratelimit._decorator import Limit, bind_limits

from .._native import APIRouter
from ._options import QueryOptions

_Handler = TypeVar("_Handler", bound=Callable[..., object])


class Router(APIRouter):
    """FastAPI router with an HTTP QUERY decorator."""

    def __init__(self, *, limits: Sequence[Limit] = (), **options: object) -> None:
        self.limits = limits
        super().__init__(**options)  # pyright: ignore[reportArgumentType]

    def add_api_route(self, path: str, endpoint: Callable[..., object], **options: object) -> None:
        if self.limits:
            endpoint = bind_limits(endpoint, self.limits, suffix=path)
        super().add_api_route(path, endpoint, **options)  # pyright: ignore[reportArgumentType]

    def query(self, path: str, **options: Unpack[QueryOptions]) -> Callable[[_Handler], _Handler]:
        """Register a QUERY route through FastAPI's native route API."""
        options.setdefault("include_in_schema", False)
        return self.api_route(path, methods=["QUERY"], **options)
