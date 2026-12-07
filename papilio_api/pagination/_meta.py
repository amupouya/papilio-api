from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True, slots=True)
class PagerMeta:
    """Page counts and navigation for an existing result set."""

    total_items: int
    total_pages: int
    has_prev: bool
    has_next: bool

    @classmethod
    def from_total(cls, *, page: int, per_page: int, total: int) -> Self:
        """Compute metadata for a one-based page and a known total item count."""
        if page < 1:
            raise ValueError("page must be positive.")
        if per_page < 1:
            raise ValueError("per_page must be positive.")
        if total < 0:
            raise ValueError("total must be non-negative.")

        total_pages = (total + per_page - 1) // per_page
        return cls(
            total_items=total,
            total_pages=total_pages,
            has_prev=1 < page <= total_pages + 1,
            has_next=page < total_pages,
        )


@dataclass(frozen=True, slots=True)
class CursorMeta:
    """Application-provided tokens for adjacent pages."""

    next_cursor: str | None = None
    prev_cursor: str | None = None
