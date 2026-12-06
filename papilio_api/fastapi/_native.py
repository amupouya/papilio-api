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
    from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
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
    "FileResponse",
    "Form",
    "Header",
    "JSONResponse",
    "NativeFastAPI",
    "Path",
    "Query",
    "Request",
    "StreamingResponse",
    "UploadFile",
]
