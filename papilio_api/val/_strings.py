from typing import Annotated, TypeAlias

from annotated_types import MaxLen, MinLen
from msgspec import Meta

NonEmptyStr: TypeAlias = Annotated[str, MinLen(1), Meta(min_length=1)]
Str: TypeAlias = Annotated[str, MinLen(2), MaxLen(35), Meta(min_length=2, max_length=35)]
MediumStr: TypeAlias = Annotated[str, MinLen(2), MaxLen(55), Meta(min_length=2, max_length=55)]
LongStr: TypeAlias = Annotated[str, MinLen(2), MaxLen(100), Meta(min_length=2, max_length=100)]
Text: TypeAlias = Annotated[str, MinLen(1), MaxLen(255), Meta(min_length=1, max_length=255)]
Password: TypeAlias = Annotated[str, MinLen(8), MaxLen(72), Meta(min_length=8, max_length=72)]
