from typing import Annotated, TypeAlias

from annotated_types import Ge, Gt, Le
from msgspec import Meta

INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1
INT64_MIN = -(2**63)
INT64_MAX = 2**63 - 1
UINT32_MAX = 2**32 - 1

Int: TypeAlias = Annotated[int, Ge(INT32_MIN), Le(INT32_MAX), Meta(ge=INT32_MIN, le=INT32_MAX)]
UInt: TypeAlias = Annotated[int, Ge(0), Le(UINT32_MAX), Meta(ge=0, le=UINT32_MAX)]
Int64: TypeAlias = Annotated[int, Ge(INT64_MIN), Le(INT64_MAX), Meta(ge=INT64_MIN, le=INT64_MAX)]
Id: TypeAlias = Annotated[int, Gt(0), Le(INT64_MAX), Meta(gt=0, le=INT64_MAX)]

PositiveInt: TypeAlias = Annotated[int, Gt(0), Meta(gt=0)]
NonNegativeInt: TypeAlias = Annotated[int, Ge(0), Meta(ge=0)]
Page: TypeAlias = PositiveInt
PerPage: TypeAlias = Annotated[int, Ge(1), Le(100), Meta(ge=1, le=100)]
Port: TypeAlias = Annotated[int, Ge(1), Le(65535), Meta(ge=1, le=65535)]
Rate: TypeAlias = Annotated[float, Ge(0), Le(1), Meta(ge=0, le=1)]
Rial: TypeAlias = Annotated[int, Ge(0), Le(INT64_MAX), Meta(ge=0, le=INT64_MAX)]
