# Request validation and write routes

Build the development wheel using the [contributor commands](../../CONTRIBUTING.md)
and install the FastAPI CLI extra in the application environment.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[fastapi-cli]'
```

Save this app as `profiles_app.py`. `ProfileIn` is reused for a single record,
a list, and a replacement. `ProfilePatch` describes the fields that can be
changed in a partial update. The handlers return the validated input for this
example, and the delete route demonstrates a bodyless response.

```python
from papilio_api.fastapi import (
    BaseIn,
    Controller,
    FastAPI,
    delete,
    patch,
    post,
    problem_handlers,
    put,
)


class ProfileIn(BaseIn):
    name: str


class ProfilePatch(BaseIn):
    bio: str | None = None
    notifications: bool = True


class Profiles(Controller):
    path = "/profiles"

    @post("")
    async def create(self, data: ProfileIn) -> ProfileIn:
        return data

    @post("/batch")
    async def create_many(self, data: list[ProfileIn]) -> list[ProfileIn]:
        return data

    @put("/{profile_id}")
    async def replace(self, profile_id: int, data: ProfileIn) -> ProfileIn:
        return data

    @patch("/{profile_id}")
    async def update(self, profile_id: int, data: ProfilePatch) -> dict[str, object]:
        return data.model_dump(exclude_unset=True)

    @delete("/{profile_id}", status_code=204)
    async def remove(self, profile_id: int) -> None:
        return None


app = FastAPI(controllers=[Profiles], exception_handlers=problem_handlers(validation=True))
```

```bash
papilio-fastapi run --entrypoint profiles_app:app
```

```bash
curl -i -H 'Content-Type: application/json' -d '{"name":"Alice"}' http://127.0.0.1:8000/profiles
curl -i -H 'Content-Type: application/json' -d '[{"name":"Alice"},{}]' http://127.0.0.1:8000/profiles/batch
curl -i -X PATCH -H 'Content-Type: application/json' -d '{"bio":null}' http://127.0.0.1:8000/profiles/1
```

The requests return `200`, `422`, and `200`. The last body is `{"bio":null}`.
An empty patch object returns `{}`, and `{"notifications":false}` retains the
explicit `false` value.

With `problem_handlers(validation=True)`, FastAPI's request validation errors
use the existing Problem Details format with code `invalid_input`. The batch
request above reports this issue under `errors`.

```json
{
  "location": ["body", 1, "name"],
  "detail": "Field required",
  "code": "missing"
}
```

Each issue uses FastAPI's own location, message, and error code. Custom validator
messages also become public issue details. The handler builds each issue from
those three fields and leaves the original request body and error context out of
the response. Call `problem_handlers()` to keep FastAPI's default request
validation responses while using Problem Details for Papilio HTTP exceptions.
To provide an application handler, import `RequestValidationError` from
`papilio_api.fastapi.errors` and register it in the app's `exception_handlers`.
