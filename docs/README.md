# Learn Papilio API

Keep controllers and their models in the features that own them. In your
application entry point, register the feature controllers using the framework
your application already runs.

## Choose a framework

| Start here | What you will run |
| --- | --- |
| [FastAPI quickstart](fastapi/README.md) | Install the FastAPI extra, register a feature controller, and call GET and QUERY endpoints. |
| [Litestar quickstart](litestar/README.md) | Install the Litestar extra and run a native controller with typed request parameters. |

## Add a capability

| Capability | FastAPI | Litestar |
| --- | --- | --- |
| Typed inputs | [Query models](fastapi/query.md) and [write inputs](fastapi/validation.md) | [Native request parameters and body models](litestar/README.md#declare-and-register-a-controller) |
| Results and pages | [Response helpers](fastapi/responses.md) and [pagination](pagination.md) | [Native filtering and pagination](litestar/pagination.md) |
| Dependency injection | [Dishka](fastapi/dishka.md) | [Dishka](litestar/dishka.md) |
| Security | [Authentication](fastapi/authentication.md) and [authorization](fastapi/authorization.md) | [Native authentication, guards, quotas, and CORS](litestar/security.md) |
| HTTP behavior | [Uploads](fastapi/files.md), [ETags](fastapi/conditional.md), [route lifecycle](fastapi/lifecycle.md) | [Uploads, ETags, and route lifecycle](litestar/http-tools.md) |
| Running and testing | [CLI](fastapi/cli.md), [middleware](fastapi/middleware.md), [operations](fastapi/operations.md) | [CLI](litestar/README.md#native-cli-and-http-methods) and [operations](litestar/operations.md) |

Use the shared [search metadata](search.md), [validation types](validation.md), [response models](responses.md),
and [HTTP errors](errors.md) with the model engine and framework you selected.

Use the [rate-limit policies](rate-limit.md) with FastAPI or Litestar.
