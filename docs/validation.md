# Validation types

Import aliases from the validation engine you use.

| Engine | Import | Install extra |
| --- | --- | --- |
| Pydantic | `from papilio_api.val import pydantic as val` | `pydantic`, or `fastapi` in a FastAPI app |
| msgspec | `from papilio_api.val import msgspec as val` | `msgspec` |

Each module uses its engine's native annotations and works without the other
engine installed. `papilio_api.val` is the package namespace.

## Pydantic

```python
from pydantic import BaseModel

from papilio_api.val import pydantic as val


class Query(BaseModel):
    ids: val.Ids
    per_page: val.PerPage = 20


query = Query.model_validate({"ids": [1, 2]})
```

## msgspec

```python
import msgspec

from papilio_api.val import msgspec as val


class Query(msgspec.Struct):
    ids: val.Ids
    per_page: val.PerPage = 20


query = msgspec.json.decode(b'{"ids":[1,2]}', type=Query)
```

Both examples return a typed model with a page size of 20. Both reject an empty
ID list or a page size above 100. Input coercion follows the engine you choose.

## Standard dataclasses

Annotate the dataclass with the types for the decoder that owns the input
boundary. For example, with msgspec:

```python
from dataclasses import dataclass

import msgspec

from papilio_api.val import msgspec as val


@dataclass
class Query:
    ids: val.Ids


query = msgspec.convert({"ids": [1]}, type=Query)
```

For Pydantic, use its `val` module in the same dataclass declaration and
validate with `TypeAdapter(Query).validate_python(data)`. In a FastAPI route,
annotate the request body with the dataclass and FastAPI performs validation.

## Available aliases

| Alias | Constraint |
| --- | --- |
| `Int`, `Int64` | Signed 32-bit and 64-bit integers |
| `UInt` | Unsigned 32-bit integer |
| `Id`, `Ids` | Positive signed 64-bit ID, or a list of 1–100 such IDs |
| `PositiveInt`, `NonNegativeInt` | Greater than zero, or greater than or equal to zero |
| `Page`, `PerPage` | One-based page and page size from 1 to 100 |
| `Port`, `Rate`, `Rial` | Port from 1 to 65535, ratio from 0 to 1, nonnegative signed 64-bit amount |
| `NonEmptyStr`, `Str`, `MediumStr`, `LongStr` | At least one character, or 2–35, 2–55, 2–100 characters |
| `Text`, `Password` | 1–255 and 8–72 characters respectively. Password enforces length only. |
| `Slug`, `Color`, `Key`, `Mobile`, `MediaUrl` | Slug, hex color, lowercase key, Iranian mobile number, HTTP(S) or root-relative media URL |

`UInt64` is available in the Pydantic module because msgspec's integer
constraints must fit within signed 64-bit bounds.
