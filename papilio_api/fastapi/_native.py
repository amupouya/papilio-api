from collections.abc import Callable, Coroutine

try:
    from fastapi import (
        APIRouter,
        Body,
        Cookie,
        Depends,
        File,
        Form,
        Header,
        HTTPException,
        Path,
        Query,
        Request,
        Security,
        UploadFile,
    )
    from fastapi import FastAPI as NativeFastAPI
    from fastapi.exceptions import RequestValidationError
    from fastapi.params import Depends as Dependency
    from fastapi.responses import FileResponse, Response, StreamingResponse
    from fastapi.routing import APIRoute
except ModuleNotFoundError as error:
    if error.name != "fastapi":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[fastapi] to use the FastAPI integration.",
        name=error.name,
    ) from error

ExceptionHandlers = dict[int | type[Exception], Callable[..., Coroutine[object, object, Response]]]

__all__ = [
    "APIRoute",
    "APIRouter",
    "Body",
    "Cookie",
    "Dependency",
    "Depends",
    "ExceptionHandlers",
    "File",
    "FileResponse",
    "Form",
    "Header",
    "HTTPException",
    "NativeFastAPI",
    "Path",
    "Query",
    "Request",
    "RequestValidationError",
    "Response",
    "Security",
    "StreamingResponse",
    "UploadFile",
]
