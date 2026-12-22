from collections.abc import Sequence
from typing import ClassVar

from litestar.types import ControllerRouterHandler

from papilio_api.ratelimit._decorator import Limit

from ._native import Controller as NativeController
from ._native import Router as NativeRouter


class Controller(NativeController):
    limits: ClassVar[Sequence[Limit]] = ()

    def as_router(self) -> NativeRouter:
        router = super().as_router()
        if self.limits:
            router.opt["papilio_limits"] = self.limits
        return router


class Router(NativeRouter):
    def __init__(
        self,
        path: str,
        *,
        route_handlers: Sequence[ControllerRouterHandler],
        limits: Sequence[Limit] = (),
        **options: object,
    ) -> None:
        super().__init__(path, route_handlers=route_handlers, **options)  # pyright: ignore[reportArgumentType, reportUnknownMemberType]
        if limits:
            self.opt["papilio_limits"] = limits
