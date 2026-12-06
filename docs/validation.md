# Validation types

Import shared constraints from `papilio_api.val`. They work with Pydantic and
msgspec, so the same annotations can be used in a Pydantic model, a standard
dataclass, or a msgspec struct.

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

## Pydantic and msgspec

```python
import msgspec
from pydantic import BaseModel

from papilio_api import val


class Query(BaseModel):
    ids: val.Ids
    per_page: val.PerPage = 20


class QueryStruct(msgspec.Struct):
    ids: val.Ids
    per_page: val.PerPage = 20


query = Query.model_validate({"ids": [1, 2]})
struct = msgspec.json.decode(b'{"ids":[1,2]}', type=QueryStruct)
```

Both return typed models with a page size of 20. Both reject an empty ID list
or a page size above 100. The base distribution provides msgspec. Install the
`pydantic` extra when using Pydantic outside an integration that supplies it.

## Standard dataclasses

A standard dataclass stores the annotations. Decode external data through the
validation engine you already use.

```python
from dataclasses import dataclass

import msgspec
from pydantic import TypeAdapter

from papilio_api import val


@dataclass
class Query:
    ids: val.Ids


pydantic_query = TypeAdapter(Query)
from_pydantic = pydantic_query.validate_python({"ids": [1]})
from_msgspec = msgspec.convert({"ids": [1]}, type=Query)
```

Use one decoding path per request. With the FastAPI adapter, annotate a request
body with the dataclass and FastAPI performs the boundary validation.

## Native regex aliases

Import `Slug`, `Color`, `Key`, `Mobile`, and `MediaUrl` from
`papilio_api.val.pydantic` or `papilio_api.val.msgspec`. Each uses its engine's
native regex and JSON Schema support. `Mobile` accepts the Iranian
11-digit mobile-number format. `UInt64` is available in the Pydantic module
because msgspec's integer constraints must fit within signed 64-bit bounds.
