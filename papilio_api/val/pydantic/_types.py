from typing import Annotated, TypeAlias

from .._internal import limits, patterns

try:
    from pydantic import Field
except ModuleNotFoundError as error:
    if error.name != "pydantic":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[pydantic] to use Pydantic validation types.",
        name=error.name,
    ) from error


Int: TypeAlias = Annotated[int, Field(ge=limits.INT32_MIN, le=limits.INT32_MAX)]
UInt: TypeAlias = Annotated[int, Field(ge=0, le=limits.UINT32_MAX)]
Int64: TypeAlias = Annotated[int, Field(ge=limits.INT64_MIN, le=limits.INT64_MAX)]
UInt64: TypeAlias = Annotated[int, Field(ge=0, le=2**64 - 1)]
Id: TypeAlias = Annotated[int, Field(gt=0, le=limits.INT64_MAX)]
Ids: TypeAlias = Annotated[list[Id], Field(min_length=1, max_length=limits.MAX_IDS)]
PositiveInt: TypeAlias = Annotated[int, Field(gt=0)]
NonNegativeInt: TypeAlias = Annotated[int, Field(ge=0)]
Page: TypeAlias = PositiveInt
PerPage: TypeAlias = Annotated[int, Field(ge=1, le=limits.MAX_PER_PAGE)]
Port: TypeAlias = Annotated[int, Field(ge=1, le=limits.MAX_PORT)]
Rate: TypeAlias = Annotated[float, Field(ge=0, le=1)]
Rial: TypeAlias = Annotated[int, Field(ge=0, le=limits.INT64_MAX)]

NonEmptyStr: TypeAlias = Annotated[str, Field(min_length=1)]
Str: TypeAlias = Annotated[
    str, Field(min_length=limits.MIN_STR_LENGTH, max_length=limits.MAX_STR_LENGTH)
]
MediumStr: TypeAlias = Annotated[
    str, Field(min_length=limits.MIN_STR_LENGTH, max_length=limits.MAX_MEDIUM_STR_LENGTH)
]
LongStr: TypeAlias = Annotated[
    str, Field(min_length=limits.MIN_STR_LENGTH, max_length=limits.MAX_LONG_STR_LENGTH)
]
Text: TypeAlias = Annotated[str, Field(min_length=1, max_length=limits.MAX_TEXT_LENGTH)]
Password: TypeAlias = Annotated[
    str, Field(min_length=limits.MIN_PASSWORD_LENGTH, max_length=limits.MAX_PASSWORD_LENGTH)
]
Slug: TypeAlias = Annotated[
    str,
    Field(
        min_length=limits.MIN_SLUG_LENGTH,
        max_length=limits.MAX_SLUG_LENGTH,
        pattern=patterns.SLUG + "$",
    ),
]
Color: TypeAlias = Annotated[str, Field(pattern=patterns.COLOR + "$")]
Key: TypeAlias = Annotated[str, Field(max_length=limits.MAX_KEY_LENGTH, pattern=patterns.KEY + "$")]
Mobile: TypeAlias = Annotated[str, Field(pattern=patterns.MOBILE + "$")]
MediaUrl: TypeAlias = Annotated[
    str, Field(max_length=limits.MAX_MEDIA_URL_LENGTH, pattern=patterns.MEDIA_URL + "$")
]
