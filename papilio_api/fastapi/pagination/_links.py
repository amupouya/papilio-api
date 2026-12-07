from starlette.datastructures import URL

from ..._http._page import PageLinks as PageLinks
from ...pagination import PagerMeta


def page_links(url: URL, *, page: int, pager: PagerMeta) -> PageLinks:
    """Build adjacent links using the pager for the current page."""
    prev_link = str(url.include_query_params(page=page - 1)) if pager.has_prev else None
    next_link = str(url.include_query_params(page=page + 1)) if pager.has_next else None
    return PageLinks(prev=prev_link, next=next_link)
