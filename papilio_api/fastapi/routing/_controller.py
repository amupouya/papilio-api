from __future__ import annotations

from collections.abc import Callable, Sequence
from enum import Enum
from typing import TYPE_CHECKING, ClassVar

from .._native import APIRoute, Dependency, Depends
from ..middleware.rate_limit import RateLimit
from ._declarations import declared_routes
from ._router import Router

if TYPE_CHECKING:
    from papilio_api.ratelimit import Rule


class Controller:
    """Group decorated routes under a common path and router configuration."""

    path: ClassVar[str] = ""
    tags: ClassVar[Sequence[str | Enum]] = ()
    dependencies: ClassVar[Sequence[Dependency]] = ()
    deprecated: ClassVar[bool | None] = None
    route_class: ClassVar[type[APIRoute]] = APIRoute
    rate_limit: ClassVar[str | Rule | None] = None


def controller_router(
    controller_type: type[Controller],
    *,
    bind_limit: Callable[[str | Rule, str], RateLimit],
    route_class: type[APIRoute] | None = None,
) -> Router:
    controller = controller_type()
    tags = list(controller.tags)
    router = Router(
        prefix=controller.path,
        tags=tags,
        dependencies=controller.dependencies,
        deprecated=controller.deprecated,
        route_class=controller.route_class if route_class is None else route_class,
    )
    scope = f"controller:{controller_type.__module__}.{controller_type.__qualname__}"
    default_limit = None
    if controller.rate_limit is not None:
        default_limit = bind_limit(controller.rate_limit, scope)

    members: dict[str, object] = {}
    for base in reversed(controller_type.__mro__):
        attributes = vars(base)
        members.update(attributes)

    for name, member in members.items():
        declared = declared_routes(member)
        if not declared:
            continue
        endpoint: Callable[..., object] = getattr(controller, name)
        for route in declared:
            methods = list(route.methods)
            limit = default_limit
            if route.rate_limit is not None:
                ordered = sorted(methods)
                method_scope = ",".join(ordered)
                route_scope = f"{scope}:{method_scope}:{route.path}"
                limit = bind_limit(route.rate_limit, route_scope)

            options = route.options
            if limit is not None:
                dependencies = options.get("dependencies") or ()
                dependency = Depends(limit)
                options = options.copy()
                options["dependencies"] = [*dependencies, dependency]
            router.add_api_route(route.path, endpoint, methods=methods, **options)

    return router
