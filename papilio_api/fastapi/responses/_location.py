from typing import Annotated, TypeAlias

from .._native import Depends, Request, Response


class _Location:
    def __init__(self, request: Request, response: Response) -> None:
        self._request = request
        self._response = response

    def to(self, name: str, /, **path_params: object) -> None:
        """Set the Location header to the URL of a named route."""
        url = self._request.url_for(name, **path_params)
        self._response.headers["Location"] = str(url)


async def _location(request: Request, response: Response) -> _Location:
    return _Location(request, response)


Location: TypeAlias = Annotated[_Location, Depends(_location)]
