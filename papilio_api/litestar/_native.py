try:
    from litestar import (
        Controller,
        Litestar,
        Request,
        Response,
        Router,
        delete,
        get,
        head,
        patch,
        post,
        put,
        route,
    )
except ModuleNotFoundError as error:
    if error.name != "litestar":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[litestar] to use the Litestar integration.", name=error.name
    ) from error

__all__ = [
    "Controller",
    "Litestar",
    "Request",
    "Response",
    "Router",
    "delete",
    "get",
    "head",
    "patch",
    "post",
    "put",
    "route",
]
