# Authentication in FastAPI

Use `authenticate()` to turn an application verifier into a FastAPI dependency.
The dependency returns the application's identity type. The verifier is an async
callable that accepts the credential and returns that identity or `None`.

## Bearer tokens and API keys

Build the development wheel using the [contributor commands](../../CONTRIBUTING.md)
and install the FastAPI CLI extra.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[fastapi-cli]'
```

Save this example as `auth_app.py`. The verifier functions and the `Account`
class belong to the application. This example uses fixed credentials for local
requests. Use your application's credential service in their place.

```python
from dataclasses import dataclass
from typing import Annotated

from papilio_api.fastapi import Controller, Depends, FastAPI, get
from papilio_api.fastapi.security import APIKeyHeader, authenticate


@dataclass(frozen=True)
class Account:
    id: str


async def verify_access_token(token: str) -> Account | None:
    return Account(id="alice") if token == "demo-token" else None


async def verify_service_key(key: str) -> Account | None:
    return Account(id="reports-service") if key == "demo-key" else None


current_user = authenticate(verify_access_token)
service_key = APIKeyHeader(name="X-Service-Key", auto_error=False)
current_service = authenticate(
    verify_service_key,
    credential=service_key,
    challenge="APIKey",
)


class Accounts(Controller):
    @get("/me")
    async def me(self, user: Annotated[Account, Depends(current_user)]) -> Account:
        return user

    @get("/service")
    async def service(self, service: Annotated[Account, Depends(current_service)]) -> Account:
        return service


app = FastAPI(controllers=[Accounts])
```

```bash
papilio-fastapi run --entrypoint auth_app:app
```

```bash
curl -i -H 'Authorization: Bearer demo-token' http://127.0.0.1:8000/me
curl -i http://127.0.0.1:8000/me
curl -i -H 'X-Service-Key: demo-key' http://127.0.0.1:8000/service
```

The responses are `200` with `{"id":"alice"}`, `401` with
`WWW-Authenticate: Bearer`, and `200` with `{"id":"reports-service"}`. An
incorrect credential also returns `401`. FastAPI adds the Bearer and API-key
schemes to OpenAPI. Set `scheme_name=` on a native credential dependency to
identify a scheme when the application uses more than one of its kind.

`credential=` also accepts your own FastAPI dependency. It can read headers or
another request value and return the input type expected by your verifier.
Return `None` to use the configured challenge for a missing credential. Set
`auto_error=False` on a native extractor to have `authenticate()` handle that
case. If an extractor or verifier raises an exception, the application's
normal exception handling applies.

## Use an application dependency with Dishka

Use `BearerToken` when the dependency itself needs a request-scoped service or
controls the rejection response. Install the Dishka extra in the same
environment.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[fastapi-cli,fastapi-dishka]'
```

Save this example as `session_app.py`. `SessionService` is a small example of
application code. It can be replaced by a service that uses a repository or an
identity provider configured by the application.

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Annotated

from dishka import Provider, Scope, make_async_container

from papilio_api.errors import UnauthorizedError
from papilio_api.fastapi import Controller, Depends, FastAPI, get, problem_handlers
from papilio_api.fastapi.dependencies.dishka import FromDishka, inject, setup_dishka
from papilio_api.fastapi.security import BearerToken


@dataclass(frozen=True)
class Account:
    id: str


class SessionService:
    async def find_user(self, token: str) -> Account | None:
        return Account(id="alice") if token == "demo-token" else None


@inject
async def current_user(token: BearerToken, sessions: FromDishka[SessionService]) -> Account:
    user = await sessions.find_user(token)
    if user is None:
        raise UnauthorizedError(challenge='Bearer error="invalid_token"')
    return user


class Accounts(Controller):
    @get("/me")
    async def me(self, user: Annotated[Account, Depends(current_user)]) -> Account:
        return user


provider = Provider()
provider.provide(SessionService, scope=Scope.REQUEST)
container = make_async_container(provider)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await container.close()


app = FastAPI(
    controllers=[Accounts],
    exception_handlers=problem_handlers(),
    lifespan=lifespan,
)
setup_dishka(container, app)
```

```bash
papilio-fastapi run --entrypoint session_app:app
```

```bash
curl -i -H 'Authorization: Bearer demo-token' http://127.0.0.1:8000/me
curl -i -H 'Authorization: Bearer wrong-token' http://127.0.0.1:8000/me
```

The first request returns `200` with `{"id":"alice"}`. The second returns `401`
as `application/problem+json` with the challenge set by the application's
dependency. Dishka owns the request scope, and the app closes the container
at shutdown.

Continue with [controller and route authorization](authorization.md) to check
permissions using the same identity dependency.
