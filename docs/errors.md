# HTTP errors

Raise a named exception from `papilio_api.errors` and choose the error
format when constructing the app. Use `error_handlers()` for
`{"success": false, "error": {...}}` JSON or `problem_handlers()` for
standard Problem Details.

## Use the JSON error envelope

```python
from papilio_api.fastapi import FastAPI, error_handlers

app = FastAPI(exception_handlers=error_handlers())
```

For Litestar, import `Litestar` and `error_handlers` from
`papilio_api.litestar` and pass the same `exception_handlers=` option.
A route can raise the same exception in either framework:

```python
from papilio_api.errors import NotFoundError

raise NotFoundError("Report was not found.", code="report_not_found")
```

The client gets HTTP 404 with `Content-Type: application/json`.

```json
{"success": false, "error": {"code": "report_not_found", "detail": "Report was not found."}}
```

- `error.code` is machine-readable. Set it explicitly for domain-specific
  failures. Otherwise Papilio uses the HTTP status name, such as `not_found`.
- `error.issues` contains field locations and messages for invalid input.
  FastAPI keeps its native 422 for request validation and Litestar keeps its
  native 400. An explicit `InvalidInputError` carries HTTP 422 in either app.
- `error.meta` contains optional public metadata, such as conflict fields or a
  rate-limit budget. A custom problem type or instance, if present, is also
  nested in `error`.
- Native routing errors, including 404 and 405, and Papilio rate-limit
  rejections use the same format. HTTP headers such as `Allow`,
  `WWW-Authenticate`, and `Retry-After` are still headers.
- An unexpected exception gives the client a generic 500. FastAPI leaves the
  traceback to the ASGI server, and Litestar logs it. Keep FastAPI debug mode
  off when you want the production 500 response. Do not send private
  request data in public exception messages.

`HTTPError.to_error()` returns the typed contents of `error` for custom
integrations. Use `error_handlers()` or `problem_handlers()`, not both.
The app's native OpenAPI response declarations still control its response
documentation.

## Use standard Problem Details

Select `problem_handlers()` when the caller expects
`application/problem+json`. See the [FastAPI quickstart](fastapi/README.md)
for a runnable app.

```python
from papilio_api.errors import InvalidInputError, NotFoundError, UnauthorizedError, ValidationIssue

missing = NotFoundError("Report was not found.", code="report_not_found")
auth = UnauthorizedError(challenge="Bearer", code="authentication_required")
issue = ValidationIssue(("body", "ids", 0), "Expected a positive ID.", code="positive")
invalid = InvalidInputError([issue])
```

Raise these exceptions at the application boundary. `missing` produces HTTP
404 and an `application/problem+json` response. The
`papilio_api.errors.ProblemDetails` import continues to describe the shared
dictionary returned by `HTTPError.to_problem()`.

```json
{
  "success": false,
  "type": "about:blank",
  "title": "Not Found",
  "status": 404,
  "detail": "Report was not found.",
  "code": "report_not_found"
}
```

`UnauthorizedError` writes `WWW-Authenticate`. `MethodNotAllowedError` writes
`Allow`, and `TooManyRequestsError(retry_after=30)` writes `Retry-After`.
`InvalidInputError` emits explicit, public field issues under `errors` with
HTTP 422. FastAPI's native validation responses keep their usual behavior with
`problem_handlers()`. Use `problem_handlers(validation=True)` to map them to the
same error format. [FastAPI request validation](fastapi/validation.md)

## Available exceptions

| HTTP status | Exception |
| --- | --- |
| 400 | `BadRequestError` |
| 401 | `UnauthorizedError` |
| 403 | `ForbiddenError` |
| 404 | `NotFoundError` |
| 405 | `MethodNotAllowedError` |
| 406 | `NotAcceptableError` |
| 409 | `ConflictError` |
| 410 | `GoneError` |
| 412 | `PreconditionFailedError` |
| 413 | `PayloadTooLargeError` |
| 415 | `UnsupportedMediaTypeError` |
| 422 | `InvalidInputError` |
| 429 | `TooManyRequestsError` |
| 500 | `InternalServerError` |
| 502 | `BadGatewayError` |
| 503 | `ServiceUnavailableError` |
| 504 | `GatewayTimeoutError` |

Existing imports such as `Conflict` are aliases for their corresponding
`*Error` classes.

## Use typed metadata

`ConflictError`, `NotFoundError` and `TooManyRequestsError` accept typed public
metadata. A custom exception can inherit from `HTTPError[YourMeta]` and set its
HTTP status. Supply JSON-compatible public fields in `meta`.

```python
from papilio_api.errors import ConflictError

error = ConflictError("The slug already exists.", code="slug_conflict", meta={"fields": ["slug"]})
```

Raising this exception in FastAPI returns HTTP 409 with
`"meta": {"fields": ["slug"]}` alongside the Problem Details fields or under
`error.meta` in the JSON envelope. Use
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
