# HTTP errors

Raise a named exception from `papilio_api.errors` and opt into
`problem_handlers()` when constructing the FastAPI app. See the
[FastAPI quickstart](fastapi/README.md) for a runnable app.

```python
from papilio_api.errors import InvalidInput, NotFound, Unauthorized, ValidationIssue

missing = NotFound("Report was not found.", code="report_not_found")
auth = Unauthorized(challenge="Bearer", code="authentication_required")
issue = ValidationIssue(("body", "ids", 0), "Expected a positive ID.", code="positive")
invalid = InvalidInput([issue])
```

Raise these exceptions at the application boundary. `missing` produces HTTP
404 and an `application/problem+json` response. The
`papilio_api.errors.ProblemDetails` import continues to describe the shared
dictionary returned by `HTTPError.to_problem()`.

```json
{
  "type": "about:blank",
  "title": "Not Found",
  "status": 404,
  "detail": "Report was not found.",
  "code": "report_not_found"
}
```

`Unauthorized` writes `WWW-Authenticate`. `MethodNotAllowed` writes
`Allow`, and `TooManyRequests(retry_after=30)` writes `Retry-After`.
`InvalidInput` emits explicit, public field issues under `errors` with
HTTP 422. FastAPI's native validation responses keep their usual behavior.

The module also provides `BadRequest`, `Forbidden`, `NotAcceptable`,
`Conflict`, `Gone`, `PreconditionFailed`, `PayloadTooLarge`,
`UnsupportedMediaType`, `InternalServerError`, `BadGateway`,
`ServiceUnavailable`, and `GatewayTimeout`.

## Use typed metadata

`Conflict`, `NotFound` and `TooManyRequests` accept their own typed public
metadata. A custom exception can inherit from `HTTPError[YourMeta]` and set
its HTTP status. Supply JSON-compatible public fields in `meta`.

```python
from papilio_api.errors import Conflict

error = Conflict("The slug already exists.", code="slug_conflict", meta={"fields": ["slug"]})
```

Raising this exception in FastAPI returns HTTP 409 with
`"meta": {"fields": ["slug"]}` alongside the Problem Details fields. Use
`NotFoundMeta` for a public resource and identifier and `RateLimitMeta` for
the quota the app chooses to expose.

## Select an output model

Use the projection that matches the serializer in use.

```python
model = error.as_dataclass()
public_body = error.to_problem()

pydantic_json = error.as_pydantic().model_dump_json(exclude_unset=True)
msgspec_model = error.as_msgspec()
```

`as_dataclass()` returns a model with attributes. Use `to_problem()` for the
wire dictionary with absent members omitted. Install the `pydantic` extra for
`as_pydantic()` or the `msgspec` extra for `as_msgspec()`. FastAPI uses Pydantic
through the existing `problem_handlers()` option. For a more specific model,
pass its type explicitly. For example, with a Pydantic `ConflictBodyMeta`
whose `fields` field is `list[str]`, use
`error.as_pydantic(PydanticError[ConflictBodyMeta])` with `PydanticError`
imported from `papilio_api.responses.pydantic`. The msgspec method accepts a
Struct type in the same way.

For custom Pydantic metadata on Python 3.11, use a `BaseModel` or
`typing_extensions.TypedDict` as the output type.

[Problem Details (RFC 9457)](https://www.rfc-editor.org/rfc/rfc9457.html)
