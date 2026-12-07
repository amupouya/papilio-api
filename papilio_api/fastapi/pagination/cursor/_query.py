from ....val.pydantic import PerPage
from ...inputs import BaseQry


class CursorQry(BaseQry):
    """Native query fields for cursor pagination."""

    cursor: str | None = None
    per_page: PerPage = 20
