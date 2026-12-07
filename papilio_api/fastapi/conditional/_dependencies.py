from dataclasses import dataclass
from typing import Annotated, TypeAlias

from .._native import Depends, Request, Response
from ._etag import require_match
from ._read import conditional_read


@dataclass(frozen=True, slots=True)
class _ConditionalRead:
    _request: Request
    _response: Response

    def __call__(self, etag: str, *, cache_control: str | None = None) -> Response | None:
        """Set cache headers and return a 304 when the current ETag matches."""
        return conditional_read(self._request, self._response, etag, cache_control=cache_control)


@dataclass(frozen=True, slots=True)
class _IfMatch:
    _request: Request

    def require(self, etag: str, *, required: bool = False) -> None:
        """Check the request's If-Match header against the current ETag."""
        require_match(self._request, etag, required=required)


async def _bind_conditional_read(request: Request, response: Response) -> _ConditionalRead:
    return _ConditionalRead(request, response)


async def _bind_if_match(request: Request) -> _IfMatch:
    return _IfMatch(request)


ConditionalRead: TypeAlias = Annotated[_ConditionalRead, Depends(_bind_conditional_read)]
IfMatch: TypeAlias = Annotated[_IfMatch, Depends(_bind_if_match)]
