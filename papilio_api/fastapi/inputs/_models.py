from pydantic import BaseModel


class BaseIn(BaseModel, extra="ignore"):
    """An input model that ignores undeclared fields by default."""


class BaseQry(BaseIn):
    """An input model for FastAPI's native Query marker."""
