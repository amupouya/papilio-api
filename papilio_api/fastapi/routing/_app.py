from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Unpack

from .._native import NativeFastAPI, Request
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
        super().__init__(**options)
        bind_limit = controller_limit_factory(
            self, strategy=rate_limit_strategy, key=rate_limit_key
        )
        for controller in controllers:
            router = controller_router(controller, bind_limit=bind_limit)
            self.include_router(router)
