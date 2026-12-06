from typing import Any

from pydantic import BeforeValidator
from pydantic.fields import FieldInfo
from qs_codec import DecodeOptions, decode

from .._native import Query

_OPTIONS = DecodeOptions(list_limit=1000)


def FilterQuery(group: str = "filters") -> Any:
    """Read bracketed keys for one query group before model validation."""
    prefix = f"{group}["

    def belongs_to_group(key: str) -> bool:
        return key == group or key.startswith(prefix)

    def decode_group(values: dict[str, object]) -> dict[str, object]:
        keys = tuple(filter(belongs_to_group, values))
        if not keys:
            return values

        params = values.copy()
        group_values = map(params.pop, keys)
        filters = dict(zip(keys, group_values, strict=True))
        params.update(decode(filters, _OPTIONS))
        return params

    query: FieldInfo = Query()
    query.metadata.append(BeforeValidator(decode_group))
    return query
