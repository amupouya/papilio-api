from typing import Any

from pydantic import BeforeValidator
from pydantic.fields import FieldInfo
from qs_codec import DecodeOptions, decode

from .._native import Query

_OPTIONS = DecodeOptions(list_limit=1000)


def FilterQuery(group: str = "filters") -> Any:
    """Read bracketed keys for one query group before model validation."""
    prefix = f"{group}["

    def decode_group(values: dict[str, object]) -> dict[str, object]:
        filters: dict[str, object] = {}
        params: dict[str, object] = {}
        for key, value in values.items():
            target = filters if key == group or key.startswith(prefix) else params
            target[key] = value
        if not filters:
            return values
        params.update(decode(filters, _OPTIONS))
        return params

    query: FieldInfo = Query()
    query.metadata.append(BeforeValidator(decode_group))
    return query
