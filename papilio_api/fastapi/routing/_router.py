from collections.abc import Callable
from typing import Any, TypeVar

from .._native import APIRouter

_Handler = TypeVar("_Handler", bound=Callable[..., object])


class Router(APIRouter):
    """FastAPI router with an HTTP QUERY decorator."""

    def query(
        self, path: str, *, include_in_schema: bool = False, **options: Any
    ) -> Callable[[_Handler], _Handler]:
        """Register a QUERY route through FastAPI's native route API."""
        return self.api_route(
            path,
            methods=["QUERY"],
            include_in_schema=include_in_schema,
            **options,
        )
