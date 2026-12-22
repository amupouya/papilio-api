from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, TypeAlias

if TYPE_CHECKING:
    from limits import RateLimitItem


class Result(Protocol):
    """Common admission result, including native Papilio Redis decisions."""

    @property
    def allowed(self) -> bool: ...

    @property
    def limit(self) -> int | None: ...

    @property
    def remaining(self) -> int | None: ...

    @property
    def retry_after_ms(self) -> int: ...


Take: TypeAlias = Callable[[str], Awaitable[Result]]


@dataclass(frozen=True, slots=True)
class Decision:
    allowed: bool
    limit: int | None
    remaining: int | None = None
    retry_after_ms: int = 0


@dataclass(frozen=True, slots=True)
class Rule:
    """A quota declaration prepared once per route, controller, or middleware."""

    _build: Callable[[str], Take]
    rolling: Callable[[str], Rule] | None = None

    def prepare(self, scope: str, /) -> Take:
        if not scope:
            raise ValueError("A quota scope is required.")
        return self._build(scope)


def quota_item(quota: str, /) -> RateLimitItem:
    from limits import parse

    item = parse(quota)
    if item.amount < 1 or item.get_expiry() < 1:
        raise ValueError("Quota and period must be positive.")
    return item
