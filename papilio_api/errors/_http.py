from __future__ import annotations

from collections.abc import Mapping
from http import HTTPStatus
from typing import TYPE_CHECKING, ClassVar, Generic, TypeVar, overload

from ..responses import Error, ErrorDetail
from ..responses.dataclass import Error as DataclassError
from ._envelope import status_code_name

if TYPE_CHECKING:
    from msgspec import Struct
    from pydantic import BaseModel

    from ..responses.msgspec import Error as MsgspecError
    from ..responses.pydantic import Error as PydanticError

_Meta = TypeVar("_Meta", bound=Mapping[str, object] | None, covariant=True)
_Model = TypeVar("_Model", bound="BaseModel")
_Struct = TypeVar("_Struct", bound="Struct")


class HTTPError(Exception, Generic[_Meta]):
    """An explicit HTTP error with a detail safe to send to the caller."""

    status_code: ClassVar[HTTPStatus] = HTTPStatus.INTERNAL_SERVER_ERROR

    def __init__(
        self,
        detail: str | None = None,
        *,
        code: str | None = None,
        problem_type: str = "about:blank",
        instance: str | None = None,
        headers: Mapping[str, str] | None = None,
        meta: _Meta | None = None,
    ) -> None:
        self.detail = self.status_code.phrase if detail is None else detail
        self.code = code
        self.problem_type = problem_type
        self.instance = instance
        self.headers = headers
        self._meta = meta
        super().__init__(self.detail)

    @property
    def meta(self) -> _Meta | None:
        return self._meta

    def to_problem(self) -> Error:
        """Return the RFC 9457 representation of this error."""
        problem: Error = {
            "success": False,
            "type": self.problem_type,
            "title": self.status_code.phrase,
            "status": self.status_code.value,
            "detail": self.detail,
        }
        if self.code is not None:
            problem["code"] = self.code
        if self.instance is not None:
            problem["instance"] = self.instance
        if self.meta is not None:
            problem["meta"] = self.meta
        return problem

    def to_error(self) -> ErrorDetail:
        """Return the public error details for a JSON failure envelope."""
        error: ErrorDetail = {
            "code": status_code_name(self.status_code) if self.code is None else self.code,
            "detail": self.detail,
        }
        if self.problem_type != "about:blank":
            error["type"] = self.problem_type
        if self.instance is not None:
            error["instance"] = self.instance
        if self.meta is not None:
            error["meta"] = self.meta
        return error

    def as_dataclass(self) -> DataclassError[Mapping[str, object]]:
        """Return the public error as a standard-library dataclass."""
        problem = self.to_problem()
        return DataclassError(**problem)

    @overload
    def as_pydantic(self) -> PydanticError[dict[str, object]]: ...

    @overload
    def as_pydantic(self, model: type[_Model]) -> _Model: ...

    def as_pydantic(self, model: type[BaseModel] | None = None) -> BaseModel:
        """Validate the public error body with a Pydantic model."""
        if model is None:
            from ..responses.pydantic import DefaultError

            model = DefaultError
        problem = self.to_problem()
        return model.model_validate(problem)

    @overload
    def as_msgspec(self) -> MsgspecError[dict[str, object]]: ...

    @overload
    def as_msgspec(self, model: type[_Struct]) -> _Struct: ...

    def as_msgspec(self, model: type[Struct] | None = None) -> Struct:
        """Convert the public error body into a msgspec Struct."""
        if model is None:
            from ..responses.msgspec import DefaultError

            model = DefaultError

        from msgspec import convert

        problem = self.to_problem()
        return convert(problem, type=model)


def with_header(headers: Mapping[str, str] | None, name: str, value: str) -> dict[str, str]:
    normalized = name.lower()
    result = {key: value for key, value in (headers or {}).items() if key.lower() != normalized}
    result[name] = value
    return result
