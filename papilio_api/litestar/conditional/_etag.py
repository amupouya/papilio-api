from litestar.datastructures import State
from litestar.exceptions import HTTPException

from ..._http._etag import matches_etag
from .._native import Request, Response

_Request = Request[object, object, State]


def not_modified(request: _Request, etag: str) -> bool:
    """Check If-None-Match on a GET or HEAD using the current entity-tag."""
    if request.method not in ("GET", "HEAD"):
        return False
    values = request.headers.getall("if-none-match", [])
    return bool(values) and matches_etag(values, etag, weak=True)


def conditional_read(
    request: _Request, etag: str, *, cache_control: str | None = None
) -> Response[None] | None:
    """Return a native 304 response when the current entity-tag matches."""
    if not not_modified(request, etag):
        return None
    headers = {"ETag": etag}
    if cache_control is not None:
        headers["Cache-Control"] = cache_control
    return Response(None, status_code=304, headers=headers)


def require_match(request: _Request, etag: str, *, required: bool = False) -> None:
    """Check If-Match against an existing representation before a change."""
    values = request.headers.getall("if-match", [])
    if not values:
        if required:
            raise HTTPException(status_code=428, detail="If-Match is required.")
        return

    if not matches_etag(values, etag, weak=False):
        raise HTTPException(status_code=412, detail="If-Match does not match the current ETag.")
