from typing import Annotated

from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .._native import Security

_bearer = HTTPBearer()


async def read_bearer_token(
    credentials: Annotated[HTTPAuthorizationCredentials, Security(_bearer)],
) -> str:
    return credentials.credentials


BearerToken = Annotated[str, Security(read_bearer_token)]
