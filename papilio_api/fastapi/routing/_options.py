from collections.abc import Callable, Sequence
from enum import Enum
from typing import Generic, Required, TypedDict, TypeVar

from fastapi.datastructures import DefaultPlaceholder
from fastapi.telemetry import TelemetryConfig
from fastapi.types import IncEx
from pydantic import AnyUrl
from starlette.middleware import Middleware
from starlette.routing import BaseRoute
from starlette.types import Lifespan

from .._native import APIRoute, APIRouter, Dependency, ExceptionHandlers, NativeFastAPI, Response

_App = TypeVar("_App", bound=NativeFastAPI)


class _FormLimits(TypedDict, total=False):
    max_fields: int
    max_files: int
    max_part_size: int


class _RouteOptions(TypedDict, total=False):
    response_model: object
    status_code: int | None
    tags: list[str | Enum] | None
    dependencies: Sequence[Dependency] | None
    summary: str | None
    description: str | None
    response_description: str
    responses: dict[int | str, dict[str, object]] | None
    deprecated: bool | None
    operation_id: str | None
    response_model_include: IncEx | None
    response_model_exclude: IncEx | None
    response_model_by_alias: bool
    response_model_exclude_unset: bool
    response_model_exclude_defaults: bool
    response_model_exclude_none: bool
    include_in_schema: bool
    name: str | None
    callbacks: list[BaseRoute] | None
    openapi_extra: dict[str, object] | None
    max_body_size: int | None
    form_limits: _FormLimits | None


class RouteOptions(_RouteOptions, total=False):
    """Keyword options forwarded to FastAPI's APIRouter.add_api_route."""

    response_class: type[Response] | DefaultPlaceholder
    route_class_override: type[APIRoute] | None
    generate_unique_id_function: Callable[[APIRoute], str] | DefaultPlaceholder
    strict_content_type: bool | DefaultPlaceholder


class QueryOptions(_RouteOptions, total=False):
    """Keyword options forwarded to FastAPI's APIRouter.api_route."""

    response_class: type[Response]
    generate_unique_id_function: Callable[[APIRoute], str]


class ContactOptions(TypedDict, total=False):
    name: str | None
    url: str | AnyUrl | None
    email: str | None


class LicenseOptions(TypedDict, total=False):
    name: Required[str]
    identifier: str | None
    url: str | AnyUrl | None


class ExternalDocumentationOptions(TypedDict, total=False):
    url: Required[str | AnyUrl]
    description: str | None


class TagOptions(TypedDict, total=False):
    name: Required[str]
    description: str | None
    externalDocs: ExternalDocumentationOptions | None


class ServerVariableOptions(TypedDict, total=False):
    default: Required[str]
    enum: list[str] | None
    description: str | None


class ServerOptions(TypedDict, total=False):
    url: Required[str | AnyUrl]
    description: str | None
    variables: dict[str, ServerVariableOptions] | None


class AppOptions(TypedDict, Generic[_App], total=False):
    """Keyword options forwarded to FastAPI's application constructor."""

    telemetry: TelemetryConfig | None
    debug: bool
    routes: list[BaseRoute] | None
    title: str
    summary: str | None
    description: str
    version: str
    openapi_url: str | None
    openapi_tags: list[TagOptions] | list[dict[str, object]] | None
    servers: list[ServerOptions] | list[dict[str, object]] | None
    dependencies: Sequence[Dependency] | None
    default_response_class: type[Response]
    redirect_slashes: bool
    docs_url: str | None
    redoc_url: str | None
    swagger_ui_oauth2_redirect_url: str | None
    swagger_ui_init_oauth: dict[str, object] | None
    middleware: Sequence[Middleware] | None
    exception_handlers: ExceptionHandlers | None
    on_startup: Sequence[Callable[[], object]] | None
    on_shutdown: Sequence[Callable[[], object]] | None
    lifespan: Lifespan[_App] | None
    terms_of_service: str | None
    contact: ContactOptions | dict[str, object] | None
    license_info: LicenseOptions | dict[str, object] | None
    root_path: str
    root_path_in_servers: bool
    responses: dict[int | str, dict[str, object]] | None
    callbacks: list[BaseRoute] | None
    webhooks: APIRouter | None
    deprecated: bool | None
    include_in_schema: bool
    swagger_ui_parameters: dict[str, object] | None
    generate_unique_id_function: Callable[[APIRoute], str]
    separate_input_output_schemas: bool
    openapi_external_docs: ExternalDocumentationOptions | dict[str, object] | None
    strict_content_type: bool
    max_body_size: int | None
    form_limits: _FormLimits | None
