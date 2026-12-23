from typing import Annotated, Generic, Literal, TypeVar

from ._internal.envelope import ItemError

try:
    from pydantic import BaseModel, ConfigDict, PlainSerializer
    from typing_extensions import NotRequired, TypedDict
except ModuleNotFoundError as error:
    if error.name != "pydantic":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[pydantic] to use Pydantic response models.", name=error.name
    ) from error

_Item = TypeVar("_Item")
_Meta = TypeVar("_Meta")


class Result(BaseModel, Generic[_Item]):
    """The data returned by a successful JSON response."""

    data: _Item
    success: Literal[True] = True


class _ItemDetails(TypedDict):
    location: tuple[str | int, ...]
    code: str
    detail: NotRequired[str]


def _item_details(error: ItemError) -> _ItemDetails:
    result: _ItemDetails = {"location": error.location, "code": error.code}
    if error.detail is not None:
        result["detail"] = error.detail
    return result


class PartialResult(BaseModel, Generic[_Item]):
    """The completed results and the failures of independently processed items."""

    data: _Item
    errors: list[Annotated[ItemError, PlainSerializer(_item_details)]]
    success: Literal[True] = True


class ResultMeta(BaseModel, Generic[_Item, _Meta]):
    """The data and typed metadata returned by a successful JSON response."""

    data: _Item
    meta: _Meta
    success: Literal[True] = True


class Page(BaseModel, Generic[_Item, _Meta]):
    """A list of items and the application's typed page metadata."""

    data: list[_Item]
    meta: _Meta
    success: Literal[True] = True


class _ValidationIssue(BaseModel):
    location: tuple[str | int, ...]
    detail: str | None = None
    code: str | None = None


class Error(BaseModel, Generic[_Meta]):
    """An RFC 9457 error body with optional typed metadata."""

    model_config = ConfigDict(extra="allow")

    type: str
    title: str
    status: int
    detail: str
    instance: str | None = None
    code: str | None = None
    errors: list[_ValidationIssue] | None = None
    meta: _Meta | None = None
    success: Literal[False] = False


DefaultError = Error[dict[str, object]]
