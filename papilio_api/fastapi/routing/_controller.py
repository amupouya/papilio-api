from collections.abc import Callable, Sequence
from enum import Enum
from typing import ClassVar

from .._native import APIRoute
from ._declarations import declared_routes
from ._router import Router


class Controller:
    """Group decorated routes under a common path and router configuration."""

    path: ClassVar[str] = ""
    tags: ClassVar[Sequence[str | Enum]] = ()
    route_class: ClassVar[type[APIRoute]] = APIRoute


def controller_router(controller_type: type[Controller]) -> Router:
    controller = controller_type()
    tags = list(controller.tags)
    router = Router(prefix=controller.path, tags=tags, route_class=controller.route_class)

    members: dict[str, object] = {}
    for base in reversed(controller_type.__mro__):
        members.update(vars(base))

    for name, member in members.items():
        declared = declared_routes(member)
        if not declared:
            continue
        endpoint: Callable[..., object] = getattr(controller, name)
        for route in declared:
            methods = list(route.methods)
            router.add_api_route(route.path, endpoint, methods=methods, **route.options)

    return router
