from collections.abc import Callable
from functools import wraps
from typing import Any, ParamSpec

from pydantic import GetCoreSchemaHandler, GetPydanticSchema
from pydantic.fields import FieldInfo
from pydantic_core import CoreSchema, core_schema
from qs_codec import decode

from .._native import Query as NativeQuery
from ._models import BaseQry

_P = ParamSpec("_P")
_FILTER_FIELD = object()


def FilterQuery(*, alias: str | None = None) -> Any:
    """Declare a bracketed query field with an empty dictionary as its default."""
    field = FieldInfo.from_field(default_factory=dict, validation_alias=alias)
    field.metadata.append(_FILTER_FIELD)
    return field


def _query_schema(source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
    schema = handler(source)
    if not isinstance(source, type) or not issubclass(source, BaseQry):
        return schema

    prefixes: list[str] = []
    config = source.model_config
    for name, field in source.model_fields.items():
        if _FILTER_FIELD not in field.metadata:
            continue
        alias = field.validation_alias
        if config.get("validate_by_alias", True) and isinstance(alias, str):
            prefixes.append(f"{alias}[")
            if not config.get("validate_by_name", config.get("populate_by_name", False)):
                continue
        prefixes.append(f"{name}[")

    if not prefixes:
        return schema

    filter_prefixes = tuple(prefixes)

    def decode_filters(params: dict[str, object]) -> dict[str, object]:
        filters: dict[str, object] = {}
        remaining: dict[str, object] = {}
        for key, value in params.items():
            target = filters if key.startswith(filter_prefixes) else remaining
            target[key] = value
        if not filters:
            return params

        decoded: dict[str, object] = decode(filters)
        decoded.update(remaining)
        return decoded

    return core_schema.no_info_before_validator_function(decode_filters, schema)


_QUERY_SCHEMA = GetPydanticSchema(_query_schema)


def _with_filter_queries(query: Callable[_P, Any]) -> Callable[_P, Any]:
    @wraps(query)
    def create(*args: _P.args, **kwargs: _P.kwargs) -> Any:
        field: FieldInfo = query(*args, **kwargs)
        field.metadata.append(_QUERY_SCHEMA)
        return field

    return create


Query = _with_filter_queries(NativeQuery)
