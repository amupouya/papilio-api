from ..._http._etag import matches_etag
from .._native import HTTPException, Request


def not_modified(request: Request, etag: str) -> bool:
    """Check If-None-Match on a GET or HEAD using the current entity-tag."""
    if request.method not in ("GET", "HEAD"):
        return False
    values = request.headers.getlist("if-none-match")
    return bool(values) and matches_etag(values, etag, weak=True)


def require_match(request: Request, etag: str, *, required: bool = False) -> None:
    """Check If-Match against an existing representation before a change."""
    values = request.headers.getlist("if-match")
    if not values:
        if required:
            raise HTTPException(status_code=428, detail="If-Match is required.")
        return

    if not matches_etag(values, etag, weak=False):
        raise HTTPException(status_code=412, detail="If-Match does not match the current ETag.")
