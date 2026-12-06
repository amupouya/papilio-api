from typing import Annotated, TypeAlias

from annotated_types import MaxLen, MinLen
from msgspec import Meta

from ._numbers import Id

Ids: TypeAlias = Annotated[list[Id], MinLen(1), MaxLen(100), Meta(min_length=1, max_length=100)]
