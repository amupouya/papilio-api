from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Unpack

from .._native import APIRoute, NativeFastAPI, Request
from ..middleware.rate_limit._binding import controller_limit_factory
from ._controller import Controller, controller_router
from ._options import AppOptions

if TYPE_CHECKING:
    from limits.aio.strategies import RateLimiter


class FastAPI(NativeFastAPI):
    """FastAPI application with optional declarative controller registration."""

    def __init__(
        self,
        *,
        controllers: Sequence[type[Controller]] = (),
        rate_limit_strategy: "RateLimiter | None" = None,
        rate_limit_key: Callable[[Request], str] | None = None,
        **options: Unpack[AppOptions["FastAPI"]],
    ) -> None:
        # FastAPI reads the OpenAPI metadata from ordinary dictionaries.
        super().__init__(**options)  # pyright: ignore[reportArgumentType]
        self._bind_limit = controller_limit_factory(
            self, strategy=rate_limit_strategy, key=rate_limit_key
        )
        for controller in controllers:
            self.include_controller(controller)

    def include_controller(
        self,
        controller: type[Controller],
        *,
        prefix: str = "",
        deprecated: bool | None = None,
        route_class: type[APIRoute] | None = None,
    ) -> None:
        """Register a controller with optional application-level route settings."""
        router = controller_router(controller, bind_limit=self._bind_limit, route_class=route_class)
        self.include_router(router, prefix=prefix, deprecated=deprecated)
