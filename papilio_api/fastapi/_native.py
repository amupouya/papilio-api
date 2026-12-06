try:
    from fastapi import (
        APIRouter,
        Body,
        Cookie,
        Depends,
        File,
        Form,
        Header,
        Path,
        Query,
        Request,
        UploadFile,
    )
    from fastapi import FastAPI as NativeFastAPI
    from fastapi.responses import JSONResponse
    from fastapi.routing import APIRoute
except ModuleNotFoundError as error:
    if error.name != "fastapi":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[fastapi] to use the FastAPI integration.",
        name=error.name,
    ) from error

__all__ = [
    "APIRoute",
    "APIRouter",
    "Body",
    "Cookie",
    "Depends",
    "File",
    "Form",
    "Header",
    "JSONResponse",
    "NativeFastAPI",
    "Path",
    "Query",
    "Request",
    "UploadFile",
]
