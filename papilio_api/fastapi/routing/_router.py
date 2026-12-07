from collections.abc import Callable
from typing import TypeVar, Unpack

from .._native import APIRouter
from ._options import QueryOptions

_Handler = TypeVar("_Handler", bound=Callable[..., object])


class Router(APIRouter):
    """FastAPI router with an HTTP QUERY decorator."""

    def query(self, path: str, **options: Unpack[QueryOptions]) -> Callable[[_Handler], _Handler]:
        """Register a QUERY route through FastAPI's native route API."""
        options.setdefault("include_in_schema", False)
        return self.api_route(path, methods=["QUERY"], **options)
