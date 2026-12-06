from collections.abc import Sequence
from typing import Any

from .._native import NativeFastAPI
from ._controller import Controller, controller_router


class FastAPI(NativeFastAPI):
    """FastAPI application with optional declarative controller registration."""

    def __init__(self, *, controllers: Sequence[type[Controller]] = (), **options: Any) -> None:
        super().__init__(**options)
        for controller in controllers:
            router = controller_router(controller)
            self.include_router(router)
