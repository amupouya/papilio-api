from collections.abc import Callable
from inspect import Parameter, signature

import pytest
from fastapi import APIRouter
from fastapi import FastAPI as NativeFastAPI

from papilio_api.fastapi.routing import AppOptions, QueryOptions, RouteOptions


@pytest.mark.parametrize(
    ("native", "declared", "handled_by_papilio"),
    [
        (NativeFastAPI.__init__, AppOptions.__optional_keys__, set[str]()),
        (APIRouter.api_route, QueryOptions.__optional_keys__, {"methods"}),
        (APIRouter.add_api_route, RouteOptions.__optional_keys__, {"methods"}),
    ],
)
def test_typed_options_cover_native_fastapi_keywords(
    native: Callable[..., object], declared: frozenset[str], handled_by_papilio: set[str]
) -> None:
    keywords = {
        param.name
        for param in signature(native).parameters.values()
        if param.kind is Parameter.KEYWORD_ONLY
    }
    assert declared == keywords - handled_by_papilio
