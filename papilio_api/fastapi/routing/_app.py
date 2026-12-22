from collections.abc import Sequence
from typing import Unpack

from .._native import APIRoute, NativeFastAPI
from ._controller import Controller, controller_router
from ._options import AppOptions


class FastAPI(NativeFastAPI):
    """FastAPI application with optional declarative controller registration."""

    def __init__(
        self,
        *,
        controllers: Sequence[type[Controller]] = (),
        **options: Unpack[AppOptions["FastAPI"]],
    ) -> None:
        # FastAPI reads the OpenAPI metadata from ordinary dictionaries.
        super().__init__(**options)  # pyright: ignore[reportArgumentType]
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
        router = controller_router(controller, route_class=route_class)
        self.include_router(router, prefix=prefix, deprecated=deprecated)
