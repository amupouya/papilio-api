import re

# A comma inside a quoted entity-tag is data, not a list separator.
_TAG = re.compile(r'(?:\A|,)[ \t]*((?:W/)?"[\x21\x23-\x7e\x80-\xff]*")[ \t]*(?=,|\Z)')


def matches_etag(values: list[str], etag: str, *, weak: bool) -> bool:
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
