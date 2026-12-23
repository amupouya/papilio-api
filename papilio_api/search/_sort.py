from functools import cache
from types import UnionType
from typing import Literal, Union, get_args, get_origin

from papilio_tools.search import SortDirection

DIRECTIONS: tuple[SortDirection, ...] = get_args(SortDirection)


@cache
def sort_fields(fields: object) -> tuple[str, ...]:
    """Resolve a string Literal, including named aliases and unions, once."""
    value = getattr(fields, "__value__", fields)
    origin = get_origin(value)
    args = get_args(value)
    if origin is Literal and args and all(isinstance(arg, str) for arg in args):
        return args
    if origin in (Union, UnionType):
        keys = (key for part in args for key in sort_fields(part))
        unique = dict.fromkeys(keys)
        return tuple(unique)
    raise TypeError("Expected a Literal of field names.")
