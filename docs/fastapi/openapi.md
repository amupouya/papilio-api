# Document error responses in FastAPI

Declare the responses for each operation through FastAPI's native `responses=`
option. A security dependency supplies its security scheme. Use `responses=`
to describe the status, media type, response headers, and body the client will
receive. [FastAPI additional responses](https://fastapi.tiangolo.com/advanced/additional-responses/)

Install the CLI and rate-limit extras.

```bash
python -m pip install 'papilio-api[fastapi-cli,fastapi-rate-limit]'
```

Save this app as `profiles_app.py`. The `reader` credential identifies a caller
without write access. The `writer` credential has access to the route.

```python
from papilio_api.errors import InvalidInputError, TooManyRequestsError, ValidationIssue
from papilio_api.fastapi import BaseIn, Controller, Depends, FastAPI, post, problem_handlers
from papilio_api.fastapi.middleware import MemoryLimit
from papilio_api.ratelimit import rate_limit
from papilio_api.fastapi.security import authenticate, authorize


class ProfileIn(BaseIn):
    name: str


async def verify(token: str) -> str | None:
    return token if token in {"reader", "writer"} else None


current_user = authenticate(verify)
can_write = authorize(current_user, lambda user: user == "writer")

issue = ValidationIssue(location=("body", "name"), detail="Field required", code="missing")
invalid = InvalidInputError([issue], "One or more request fields are invalid.")
limited = TooManyRequestsError(meta={"limit": 2, "remaining": 0})


class Profiles(Controller):
    @post(
        "/profiles",
        dependencies=[Depends(can_write)],
        responses={
            401: {
                "description": "Missing or invalid credentials",
                "headers": {
                    "WWW-Authenticate": {"schema": {"type": "string"}, "example": "Bearer"}
                },
                "content": {"application/json": {"example": {"detail": "Not authenticated"}}},
            },
            403: {
                "description": "Write access required",
                "content": {"application/json": {"example": {"detail": "Forbidden"}}},
            },
            422: {
                "description": "Invalid profile",
                "content": {"application/problem+json": {"example": invalid.to_problem()}},
            },
            429: {
                "description": "Profile write quota exceeded",
                "headers": {"Retry-After": {"schema": {"type": "integer", "minimum": 0}}},
                "content": {"application/problem+json": {"example": limited.to_problem()}},
            },
        },
    )
    @rate_limit("2/minute")
    async def create(self, data: ProfileIn) -> ProfileIn:
        return data


app = FastAPI(controllers=[Profiles], exception_handlers=problem_handlers(validation=True))
app.add_middleware(MemoryLimit)
```

```bash
papilio-fastapi run --entrypoint profiles_app:app
```

On a fresh run, send these requests within one minute.

```bash
curl -i -H 'Content-Type: application/json' -d '{"name":"Alice"}' http://127.0.0.1:8000/profiles
curl -i -H 'Authorization: Bearer reader' -H 'Content-Type: application/json' -d '{"name":"Alice"}' http://127.0.0.1:8000/profiles
curl -i -H 'Authorization: Bearer writer' -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8000/profiles
curl -i -H 'Authorization: Bearer writer' -H 'Content-Type: application/json' -d '{"name":"Alice"}' http://127.0.0.1:8000/profiles
curl -i -H 'Authorization: Bearer writer' -H 'Content-Type: application/json' -d '{"name":"Bob"}' http://127.0.0.1:8000/profiles
```

With FastAPI 0.165.2, the requests return `401`, `403`, `422`, `200`, and `429`.
The authorization dependency runs before the quota. The `422` request in this
example consumes a quota slot because the route dependency runs before FastAPI
validates the parsed body fields.

Open `/docs` or inspect `paths["/profiles"]["post"]` in `/openapi.json`. The
operation shows Bearer authentication, the native `200` response model, and the
four declared errors. To describe a different error on a route, set that route's
`responses=` entry to match the body its handler returns. Add a `schema` to the
media type entry if the client needs generated types for the error body.

## Application metadata

Pass native OpenAPI metadata to `FastAPI`. Run the app and open
`/openapi.json` to see the contact under `info` and the tag under `tags`.

```python
from papilio_api.fastapi import FastAPI

app = FastAPI(
    title="Reports API",
    contact={"name": "Reports team", "email": "reports@example.com"},
    openapi_tags=[{"name": "reports", "description": "Generated reports"}],
)
```

## HTTP QUERY

FastAPI 0.165.2 serves QUERY bodies over HTTP and generates OpenAPI 3.1. Setting
`include_in_schema=True` can show the operation but leaves its request body
out of the generated schema. Setting `app.openapi_version = "3.2.0"` changes the
version label and has the same body limitation in this FastAPI release. Keep the
default for QUERY routes with a body and show the HTTP request in your guide.
OpenAPI 3.2 defines a native `query`
operation. [Papilio QUERY example](README.md#compose-and-run) · [OpenAPI 3.2 path items](https://spec.openapis.org/oas/v3.2.0.html#path-item-object)
