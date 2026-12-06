from pydantic import BaseModel, ConfigDict


class BaseIn(BaseModel):
    """An input model that ignores undeclared fields by default."""

    model_config = ConfigDict(extra="ignore")


class BaseQry(BaseIn):
    """An input model for FastAPI's native Query marker."""
