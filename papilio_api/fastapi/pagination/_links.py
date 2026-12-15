from starlette.datastructures import URL

from ..._http._page import PageLinks as PageLinks
from ...pagination import PagerMeta


def page_links(url: URL, *, page: int, pager: PagerMeta) -> PageLinks:
    """Build adjacent links using the pager for the current page."""
    prev_link = next_link = None
    if pager.has_prev:
        previous = url.include_query_params(page=page - 1)
        prev_link = str(previous)
    if pager.has_next:
        following = url.include_query_params(page=page + 1)
        next_link = str(following)
    return PageLinks(prev=prev_link, next=next_link)
