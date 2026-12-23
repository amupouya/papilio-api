# Search metadata

Install `papilio-api[search]` for standard-library dataclasses and the shared
`SortDirection` type from Papilio Tools. Add `pydantic` or `msgspec` to the
extras when using the corresponding models. The same names are available in
`papilio_api.search.dataclass`, `papilio_api.search.pydantic` and
`papilio_api.search.msgspec`.

The application chooses fields, labels, counts, bounds, ordering and access
rules. These models describe the public metadata. They perform no queries.

## Options and sorting

```python
from typing import Literal

from papilio_api.search.pydantic import (
    BoolOption,
    MultiSelectionOptions,
    Option,
    RangeOption,
    SortOptions,
)

Fields = Literal["title", "length"]
sort = SortOptions[Fields].from_literal(Fields, order_by="length", order="desc")
visible = BoolOption.from_counts({True: 15, False: 0}, true_label="yes", false_label="no")
language = Option[str](value="fr", label="French", count=4)
languages = MultiSelectionOptions[str](options=[language], total=10, batch_size=1)
length = RangeOption[int].from_bounds((0, None))
```

- `SelectionOptions[T]` and `BoolOption` use `type="select"`. A missing boolean
  bucket gets count zero. The caller supplies both labels.
- `MultiSelectionOptions[T]` uses `type="multi_select"`. Its total describes
  all available choices. The batch size is independent of the number of hits
  on the results page.
- `SortOptions[T]` returns `options`, `directions`, `order_by` and `order`.
  Supply a stable string Literal or a union of string Literals. Field extraction
  is cached per declaration. An unknown selected field raises `ValueError`.
  Validate external input with the declared fields and `SortDirection`.
- `RangeOption[T]` accepts numeric bounds such as `int`, `float` and `Decimal`.
  Use `DateRangeOption` or `DateTimeRangeOption` for temporal values.
  Both endpoints can be null. JSON-mode Pydantic and msgspec preserve decimal
  precision with strings. Use timezone-aware datetimes for instants.

For example, the range above becomes `{"type":"range","from":0,"to":null}`.
Python uses `from_` because `from` is a keyword.

## HTTP output

| Model | FastAPI | Litestar |
| --- | --- | --- |
| Pydantic | Annotate the return type with the model. | Use `PydanticPlugin(prefer_alias=True)` for JSON and schema aliases. |
| msgspec | Declare the matching Pydantic `response_model` on the route. | Return the typed Struct directly. |
| dataclass | Return the dataclass directly for ordinary fields. Use the matching Pydantic `response_model` for range aliases. | Return the dataclass directly for ordinary fields. Use `range_option.as_dict()` for the public range keys. |

For a dataclass range, plain `dataclasses.asdict()` retains `from_`. Use
`as_dict()` with encoders that lack field aliases. For a strict typed range
schema in Litestar, use the msgspec or Pydantic model. Outside HTTP, call
`model_dump(mode="json", by_alias=True)` on Pydantic models.

```python
from papilio_api.fastapi import FastAPI
from papilio_api.search import msgspec as ms
from papilio_api.search import pydantic as py

app = FastAPI()


@app.get("/length", response_model=py.RangeOption[int])
async def length_bounds() -> ms.RangeOption[int]:
    return ms.RangeOption[int].from_bounds((0, None))
```
