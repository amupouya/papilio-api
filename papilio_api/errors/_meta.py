from typing import NotRequired, TypedDict


class NotFoundMeta(TypedDict):
    """The public resource and identifier requested by a caller."""

    resource: str
    identifier: str | int


class ConflictMeta(TypedDict):
    """Public field names involved in a conflict."""

    fields: list[str]


class RateLimitMeta(TypedDict):
    """Quota information the application chooses to disclose."""

    limit: int
    remaining: NotRequired[int]
