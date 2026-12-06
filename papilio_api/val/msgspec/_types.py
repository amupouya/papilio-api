from typing import Annotated, TypeAlias

from .._internal import limits, patterns

try:
    from msgspec import Meta
except ModuleNotFoundError as error:
    if error.name != "msgspec":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[msgspec] to use msgspec validation types.",
        name=error.name,
    ) from error

# Python regex $ also matches before a final newline.
_END = r"(?![\s\S])"

Int: TypeAlias = Annotated[int, Meta(ge=limits.INT32_MIN, le=limits.INT32_MAX)]
UInt: TypeAlias = Annotated[int, Meta(ge=0, le=limits.UINT32_MAX)]
Int64: TypeAlias = Annotated[int, Meta(ge=limits.INT64_MIN, le=limits.INT64_MAX)]
Id: TypeAlias = Annotated[int, Meta(gt=0, le=limits.INT64_MAX)]
Ids: TypeAlias = Annotated[list[Id], Meta(min_length=1, max_length=limits.MAX_IDS)]
PositiveInt: TypeAlias = Annotated[int, Meta(gt=0)]
NonNegativeInt: TypeAlias = Annotated[int, Meta(ge=0)]
Page: TypeAlias = PositiveInt
PerPage: TypeAlias = Annotated[int, Meta(ge=1, le=limits.MAX_PER_PAGE)]
Port: TypeAlias = Annotated[int, Meta(ge=1, le=limits.MAX_PORT)]
Rate: TypeAlias = Annotated[float, Meta(ge=0, le=1)]
Rial: TypeAlias = Annotated[int, Meta(ge=0, le=limits.INT64_MAX)]

NonEmptyStr: TypeAlias = Annotated[str, Meta(min_length=1)]
Str: TypeAlias = Annotated[
    str, Meta(min_length=limits.MIN_STR_LENGTH, max_length=limits.MAX_STR_LENGTH)
]
MediumStr: TypeAlias = Annotated[
    str, Meta(min_length=limits.MIN_STR_LENGTH, max_length=limits.MAX_MEDIUM_STR_LENGTH)
]
LongStr: TypeAlias = Annotated[
    str, Meta(min_length=limits.MIN_STR_LENGTH, max_length=limits.MAX_LONG_STR_LENGTH)
]
Text: TypeAlias = Annotated[str, Meta(min_length=1, max_length=limits.MAX_TEXT_LENGTH)]
Password: TypeAlias = Annotated[
    str, Meta(min_length=limits.MIN_PASSWORD_LENGTH, max_length=limits.MAX_PASSWORD_LENGTH)
]
Slug: TypeAlias = Annotated[
    str,
    Meta(
        min_length=limits.MIN_SLUG_LENGTH,
        max_length=limits.MAX_SLUG_LENGTH,
        pattern=patterns.SLUG + _END,
    ),
]
Color: TypeAlias = Annotated[str, Meta(pattern=patterns.COLOR + _END)]
Key: TypeAlias = Annotated[str, Meta(max_length=limits.MAX_KEY_LENGTH, pattern=patterns.KEY + _END)]
Mobile: TypeAlias = Annotated[str, Meta(pattern=patterns.MOBILE + _END)]
MediaUrl: TypeAlias = Annotated[
    str, Meta(max_length=limits.MAX_MEDIA_URL_LENGTH, pattern=patterns.MEDIA_URL + _END)
]
