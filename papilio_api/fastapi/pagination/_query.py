from ...val.pydantic import Page, PerPage
from ..inputs import BaseQry


class PageQry(BaseQry):
    """Native query fields for one-based pagination."""

    page: Page = 1
    per_page: PerPage = 20
