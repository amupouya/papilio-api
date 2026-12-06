from typing import Annotated, TypeAlias

from annotated_types import Ge, Le

from .. import _patterns

try:
    from pydantic import Field
except ModuleNotFoundError as error:
    if error.name != "pydantic":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[pydantic] to use Pydantic validation types.",
        name=error.name,
    ) from error

UInt64: TypeAlias = Annotated[int, Ge(0), Le(2**64 - 1)]
Slug: TypeAlias = Annotated[str, Field(min_length=2, max_length=55, pattern=_patterns.SLUG)]
Color: TypeAlias = Annotated[str, Field(pattern=_patterns.COLOR)]
Key: TypeAlias = Annotated[str, Field(max_length=35, pattern=_patterns.KEY)]
Mobile: TypeAlias = Annotated[str, Field(pattern=_patterns.MOBILE)]
MediaUrl: TypeAlias = Annotated[str, Field(max_length=255, pattern=_patterns.MEDIA_URL)]
