import pytest
from litestar.connection import ASGIConnection
from litestar.datastructures import State
from litestar.handlers import BaseRouteHandler

from papilio_api.litestar import Litestar, get
from papilio_api.litestar.inputs import Request
from papilio_api.litestar.security import (
    AbstractAuthenticationMiddleware,
    AuthenticationResult,
    NotAuthorizedException,
    PermissionDeniedException,
)
from papilio_api.litestar.testing import AsyncTestClient, assert_headers

_Connection = ASGIConnection[BaseRouteHandler, object, object, State]


class ExampleAuthentication(AbstractAuthenticationMiddleware):
    async def authenticate_request(self, connection: _Connection) -> AuthenticationResult:
        authorization = connection.headers.get("authorization")
        if authorization not in ("Bearer reader", "Bearer guest"):
            raise NotAuthorizedException(headers={"WWW-Authenticate": "Bearer"})
        return AuthenticationResult(user=authorization.removeprefix("Bearer "), auth=None)


async def require_reader(connection: _Connection, _: BaseRouteHandler) -> None:
    if connection.user != "reader":
        raise PermissionDeniedException()


@pytest.mark.anyio
async def test_authentication_and_permission_guards_use_litestar_hooks() -> None:
    @get("/reports", guards=[require_reader])
    async def reports(request: Request[str, None, State]) -> dict[str, str]:
        return {"actor": request.user}

    app = Litestar(route_handlers=[reports], middleware=[ExampleAuthentication])
    async with AsyncTestClient(app=app) as client:
        anonymous = await client.get("/reports")
        denied = await client.get("/reports", headers={"Authorization": "Bearer guest"})
        accepted = await client.get("/reports", headers={"Authorization": "Bearer reader"})

    assert anonymous.status_code == 401
    assert_headers(anonymous, {"WWW-Authenticate": "Bearer"})
    assert denied.status_code == 403
    assert (accepted.status_code, accepted.json()) == (200, {"actor": "reader"})
