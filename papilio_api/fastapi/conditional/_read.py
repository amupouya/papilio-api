from .._native import Request, Response
from ._etag import not_modified


def conditional_read(
    request: Request,
    response: Response,
    etag: str,
    *,
    cache_control: str | None = None,
) -> Response | None:
    """Set cache headers and return a 304 when a GET or HEAD matches."""
    headers = response.headers
    headers["ETag"] = etag
    if cache_control is not None:
        headers["Cache-Control"] = cache_control

    if not_modified(request, etag):
        return Response(status_code=304, headers=headers)
    return None
