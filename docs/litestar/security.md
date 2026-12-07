# Authentication and permissions in Litestar

Use the native `AbstractAuthenticationMiddleware` when the application checks
credentials with an existing identity service. Return `AuthenticationResult`
with the authenticated user and application auth data. `Request.user` and
`Request.auth` expose those values to route handlers.

```python
from papilio_api.litestar import Litestar, get
from papilio_api.litestar.inputs import State
from papilio_api.litestar.security import (
    ASGIConnection,
    AbstractAuthenticationMiddleware,
    AuthenticationResult,
    BaseRouteHandler,
    NotAuthorizedException,
    PermissionDeniedException,
)

Connection = ASGIConnection[BaseRouteHandler, object, object, State]


class ReportsAuthentication(AbstractAuthenticationMiddleware):
    async def authenticate_request(self, connection: Connection) -> AuthenticationResult:
        user = await identities.authenticate(connection.headers.get("authorization"))
        if user is None:
            raise NotAuthorizedException(headers={"WWW-Authenticate": "Bearer"})
        return AuthenticationResult(user=user, auth=None)


async def require_reader(connection: Connection, route_handler: BaseRouteHandler) -> None:
    if "reports:read" not in connection.user.permissions:
        raise PermissionDeniedException()


@get("/reports", guards=[require_reader])
async def reports() -> list[str]:
    return ["weekly"]


app = Litestar(route_handlers=[reports], middleware=[ReportsAuthentication])
```

The example delegates verification to the application's `identities` service.
An unauthenticated request gets `401` with a challenge. An authenticated user
without the permission gets `403`. Declare guards on a handler, controller, or
router. Litestar also offers native JWT and session integrations for apps that
use those schemes.

Use `RateLimitConfig`, `AllowedHostsConfig`, `CORSConfig`, and `CSRFConfig`
from `papilio_api.litestar.middleware` when the application needs those native
policies. Rate-limit keys and stores belong to the application configuration.
