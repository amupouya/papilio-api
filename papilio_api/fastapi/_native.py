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

__all__ = [
    "APIRoute",
    "APIRouter",
    "Body",
    "Cookie",
    "Dependency",
    "Depends",
    "File",
    "FileResponse",
    "Form",
    "Header",
    "HTTPException",
    "NativeFastAPI",
    "Path",
    "Query",
    "Request",
    "Response",
    "Security",
    "StreamingResponse",
    "UploadFile",
]
