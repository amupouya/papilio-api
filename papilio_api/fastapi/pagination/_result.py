from dataclasses import dataclass
from typing import TypeVar

from starlette.datastructures import URL

from ...pagination import PagerMeta
from ...responses.pydantic import Page
from ._links import PageLinks, page_links
from ._query import PageQry

_Item = TypeVar("_Item")


@dataclass(frozen=True, slots=True)
class PageMeta:
    """Counts and links for a numbered page."""

    pager: PagerMeta
    links: PageLinks


def page_meta(url: URL, query: PageQry, *, total: int) -> PageMeta:
    """Build numbered page metadata from the request and a known total."""
    pager = PagerMeta.from_total(page=query.page, per_page=query.per_page, total=total)
    links = page_links(url, page=query.page, pager=pager)
    return PageMeta(pager=pager, links=links)


def page_result(
    url: URL, query: PageQry, *, items: list[_Item], total: int
) -> Page[_Item, PageMeta]:
    """Wrap an application's selected items and total in a numbered page."""
    meta = page_meta(url, query, total=total)
    return Page(data=items, meta=meta)
