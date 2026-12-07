from typing import TypeAlias

from litestar.datastructures import State
from litestar.di import NamedDependency

from ..._native import Request

RequestID: TypeAlias = NamedDependency[str | None]


async def request_id(request: Request[object, object, State]) -> str | None:
    """Read the existing ID from the native request scope."""
    value: object = request.scope["state"].get("request_id")
    return value if isinstance(value, str) else None
