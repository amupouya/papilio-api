from typing import Annotated, TypeAlias

from ..._native import Depends, Request


async def _request_id(request: Request) -> str | None:
    request_id: object = request.scope.get("state", {}).get("request_id")
    return request_id if isinstance(request_id, str) else None


RequestID: TypeAlias = Annotated[str | None, Depends(_request_id)]
