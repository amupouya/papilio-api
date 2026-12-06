try:
    from fastapi import APIRouter, Query, Request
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

__all__ = ["APIRoute", "APIRouter", "JSONResponse", "NativeFastAPI", "Query", "Request"]
