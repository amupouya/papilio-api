from collections.abc import Awaitable, Callable
from typing import Annotated, TypeVar, overload

from .._native import HTTPException, Security
from ._credentials import read_bearer_token

_Credential = TypeVar("_Credential")
_Identity = TypeVar("_Identity")
_Verifier = Callable[[_Credential], Awaitable[_Identity | None]]
_CredentialSource = Callable[..., _Credential | None | Awaitable[_Credential | None]]
_Authentication = Callable[..., Awaitable[_Identity]]


@overload
def authenticate(
    verify: _Verifier[str, _Identity],
    *,
    credential: None = None,
    challenge: str | None = None,
) -> _Authentication[_Identity]: ...


@overload
def authenticate(
    verify: _Verifier[_Credential, _Identity],
    *,
    credential: _CredentialSource[_Credential],
    challenge: str,
) -> _Authentication[_Identity]: ...


def authenticate(
    verify: Callable[..., Awaitable[_Identity | None]],
    *,
    credential: Callable[..., object] | None = None,
    challenge: str | None = None,
) -> _Authentication[_Identity]:
    """Build a FastAPI dependency that verifies credentials and returns an identity."""
    if credential is None:
        credential = read_bearer_token
    elif challenge is None:
        raise TypeError("A custom credential dependency requires a challenge.")

    source = Security(credential)
    headers = {"WWW-Authenticate": "Bearer" if challenge is None else challenge}

    async def current_identity(value: Annotated[object, source]) -> _Identity:
        if value is not None:
            identity = await verify(value)
            if identity is not None:
                return identity
        raise HTTPException(status_code=401, detail="Not authenticated", headers=headers)

    return current_identity
