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
404 and an `application/problem+json` response with the `Error` shape from
`papilio_api.responses`. The `papilio_api.errors.ProblemDetails` import remains
an alias for the same type.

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

[Problem Details (RFC 9457)](https://www.rfc-editor.org/rfc/rfc9457.html)
