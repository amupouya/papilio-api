from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PageLinks:
    """URLs of the adjacent pages, when they exist."""

    prev: str | None
    next: str | None
