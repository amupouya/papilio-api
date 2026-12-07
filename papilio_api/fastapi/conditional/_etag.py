import re

from .._native import HTTPException, Request

# A comma inside a quoted entity-tag is data, not a list separator.
_TAG = re.compile(r'(?:\A|,)[ \t]*((?:W/)?"[\x21\x23-\x7e\x80-\xff]*")[ \t]*(?=,|\Z)')


def _matches(values: list[str], etag: str, *, weak: bool) -> bool:
    value = ",".join(values).strip(" \t")
    if value == "*":
        return True
    if not weak and etag.startswith("W/"):
        return False

    expected = etag.removeprefix("W/") if weak else etag
    candidate = value.removeprefix("W/") if weak else value
    if candidate == expected:
        return _TAG.fullmatch(value) is not None

    # Split captures the matched tags between the unmatched text segments.
    parts = _TAG.split(value)
    if "".join(parts[::2]).strip(" ,\t"):
        return False
    tags = parts[1::2]
    if weak:
        return any(tag.removeprefix("W/") == expected for tag in tags)
    return expected in tags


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
