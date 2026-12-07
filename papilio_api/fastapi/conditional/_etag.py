import re

from .._native import HTTPException, Request

# A comma inside a quoted entity-tag is data, not a list separator.
_TAG_MEMBER = re.compile(r'[ \t,]*(?:((?:W/)?"[\x21\x23-\x7e\x80-\xff]*")[ \t]*(?=,|\Z)|\Z)')


def _matches(values: list[str], etag: str, *, weak: bool) -> bool:
    value = ",".join(values)
    if value.strip(" \t") == "*":
        return True
    if not weak and etag.startswith("W/"):
        return False

    expected = etag.removeprefix("W/") if weak else etag
    matched = False
    offset = 0
    while offset < len(value):
        member = _TAG_MEMBER.match(value, offset)
        if member is None:
            return False
        tag = member[1]
        if tag is not None:
            candidate = tag.removeprefix("W/") if weak else tag
            matched = matched or candidate == expected
        offset = member.end()
    return matched


def not_modified(request: Request, etag: str) -> bool:
    """Check If-None-Match on a GET or HEAD using the current entity-tag."""
    if request.method not in ("GET", "HEAD"):
        return False
    values = request.headers.getlist("if-none-match")
    return bool(values) and _matches(values, etag, weak=True)


def require_match(request: Request, etag: str, *, required: bool = False) -> None:
    """Check If-Match against an existing representation before a change."""
    values = request.headers.getlist("if-match")
    if not values:
        if required:
            raise HTTPException(status_code=428, detail="If-Match is required.")
        return

    if not _matches(values, etag, weak=False):
        raise HTTPException(status_code=412, detail="If-Match does not match the current ETag.")
