# Authorization in FastAPI

Use `authorize(identity, allows)` to build a dependency from an existing
authentication dependency and a synchronous policy. The policy receives the
typed identity and returns `True` to allow the request. The dependency returns
the same identity when allowed and responds with `403` when denied.

## Protect a controller and selected routes

Install the FastAPI CLI extra by following the
[authentication guide](authentication.md#bearer-tokens-and-api-keys). Save this
example as `reports_app.py`. The two demo credentials have different permissions.

```python
from dataclasses import dataclass
from typing import Annotated

from papilio_api.fastapi import Controller, Depends, FastAPI, get, post
from papilio_api.fastapi.security import authenticate, authorize


@dataclass(frozen=True)
class User:
    id: str
    permissions: frozenset[str]


users = {
    "reader": User("alice", frozenset({"reports:read"})),
    "exporter": User("bob", frozenset({"reports:read", "reports:export"})),
}


async def verify(token: str) -> User | None:
    return users.get(token)


current_user = authenticate(verify)
CurrentUser = Annotated[User, Depends(current_user)]
can_read = authorize(current_user, lambda user: "reports:read" in user.permissions)
can_export = authorize(current_user, lambda user: "reports:export" in user.permissions)


class Reports(Controller):
    path = "/reports"
    dependencies = (Depends(can_read),)

    @get("")
    async def list_reports(self, user: CurrentUser) -> dict[str, str]:
        return {"requested_by": user.id}

    @post("/export", dependencies=[Depends(can_export)])
    async def export(self, user: CurrentUser) -> dict[str, str]:
        return {"exported_by": user.id}


app = FastAPI(controllers=[Reports])
```

```bash
papilio-fastapi run --entrypoint reports_app:app
```

```bash
curl -i http://127.0.0.1:8000/reports
curl -i -H 'Authorization: Bearer reader' http://127.0.0.1:8000/reports
curl -i -X POST -H 'Authorization: Bearer reader' http://127.0.0.1:8000/reports/export
curl -i -X POST -H 'Authorization: Bearer exporter' http://127.0.0.1:8000/reports/export
```

The requests return `401`, `200`, `403`, and `200`, in that order. The
controller dependency runs for both routes. Export requires both policies.
FastAPI reuses `current_user` within the request, so the verifier runs once for
the policies and the handler. For standalone routers, use the same policy with
`Router(dependencies=[Depends(can_read)])` or on a route decorator.
In a subclass, use `(*Base.dependencies, Depends(policy))` to add a controller
dependency while keeping the inherited ones.

## Custom policies and rate limits

Use a regular FastAPI dependency when a policy needs path parameters, performs
I/O, or uses a custom response on denial. For example, an ownership dependency
can look up the resource by its route parameter and raise `NotFoundError` when
it is hidden from the authenticated user. Wire it through `dependencies=` and
enable `problem_handlers()` to render that error as Problem Details. A policy
dependency can use `@inject` and `FromDishka` as in the
[authentication example](authentication.md#use-an-application-dependency-with-dishka).
For OAuth2 scopes, use native `Security` with the application's OAuth2 scheme.
[FastAPI OAuth2 scopes](https://fastapi.tiangolo.com/advanced/security/oauth2-scopes/)

A controller route's [rate limit](middleware.md#rate-limit-a-controller) runs
after its declared dependencies. To count requests by identity, have a
dependency put the verified user ID in `request.state` and configure
`rate_limit_key=` to read it. Put authorization on the controller or route
decorator so requests rejected there exit before the route quota is charged.
