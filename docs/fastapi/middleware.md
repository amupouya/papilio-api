# FastAPI middleware

Select the Papilio tools you need and register them with FastAPI.

| Tool | Use |
| --- | --- |
| [`RequestLoggingMiddleware`](logging.md) | Record timing alongside Uvicorn access logs. |
| [`RequestIDMiddleware`](request-id.md) | Share a request ID in application state, the response, and timing logs. |
| `ResponseHeadersMiddleware` | Add response header defaults. |
| [`rate_limit`](#rate-limit-a-controller) | Give a controller a shared quota or a handler its own quota. |
| `RateLimit` | Limit selected endpoints or routers with `Depends`. |
| `RateLimitMiddleware` | Apply a rate policy across the app. |

Use [Starlette's built-in middleware](https://starlette.dev/middleware/) for
CORS, compression, host validation, and other native options provided by
your installed version.

## Set response header defaults

```python
from papilio_api.fastapi.middleware import ResponseHeadersMiddleware

app.add_middleware(
    ResponseHeadersMiddleware,
    headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
)
```

Header names are case-insensitive. A response that already carries a header
keeps its value. Set endpoint-specific headers on the native `Response`.

## Rate-limit a controller

Build the development wheel with the [contributor commands](../../CONTRIBUTING.md)
and install the rate-limit extra with the CLI.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[fastapi-cli,fastapi-rate-limit]'
```

Save this app as `app.py`. Routes inherit the shared controller quota. A route
that specifies its own `rate_limit` uses an independent quota.

```python
from papilio_api.fastapi import Controller, FastAPI, get, post


class Reports(Controller):
    path = "/reports"
    rate_limit = "1/minute"

    @get("")
    async def list_reports(self) -> list[str]:
        return ["daily"]

    @post("/export", rate_limit="5/minute")
    async def export(self) -> dict[str, str]:
        return {"status": "queued"}


app = FastAPI(controllers=[Reports])
```

```bash
papilio-fastapi run --entrypoint app:app
```

```bash
curl -i http://127.0.0.1:8000/reports
curl -i http://127.0.0.1:8000/reports
curl -i -X POST http://127.0.0.1:8000/reports/export
```

The requests return `200`, `429` with `Retry-After`, and `200`. The export uses
its own budget, and other routes that inherit the default share the list budget.
To limit just one handler, set `rate_limit` only on its decorator. Separate
route declarations can have separate budgets even when HTTP methods share a path.

The default strategy is a fixed window in the app's local memory and uses the
client address from FastAPI's request scope. Pass `rate_limit_strategy=` to
`FastAPI` to supply a native async `limits` strategy. For shared budgets across
workers, configure that strategy with a shared store such as `RedisStorage`
and the same key prefix. Use separate storage prefixes for independent apps or
environments that share a Redis database. Your application owns any supplied
strategy and its storage lifecycle.

Pass `rate_limit_key=` to `FastAPI` to read an identity established by your
application. The callable takes a `Request` and returns a string. Populate the
identity in authentication middleware or in a decorator dependency that runs
before the quota check. To apply a quota earlier, before route body parsing,
use the [application middleware](#rate-limit-the-whole-app).

## Rate-limit selected routes with dependencies

Use the explicit policy on a standalone router, or when routes need a custom
scope or key for a particular budget. This example uses the native async
fixed-window strategy from `limits`.

```python
from limits.aio.storage import MemoryStorage
from limits.aio.strategies import FixedWindowRateLimiter

from papilio_api.fastapi import Depends, FastAPI, Router, problem_handlers
from papilio_api.fastapi.middleware import RateLimit

storage = MemoryStorage()
strategy = FixedWindowRateLimiter(storage)
reports_limit = RateLimit("1/minute", strategy=strategy, scope="reports")
router = Router(prefix="/reports", dependencies=[Depends(reports_limit)])


@router.get("")
async def list_reports() -> list[str]:
    return ["daily"]


handlers = problem_handlers()
app = FastAPI(exception_handlers=handlers)
app.include_router(router)
```

```bash
papilio-fastapi run --entrypoint app:app
```

In another terminal, send two requests within the same minute.

```bash
curl -i http://127.0.0.1:8000/reports
curl -i http://127.0.0.1:8000/reports
```

The first request returns `200`. The second returns `429`, a `Retry-After`
header, and a Problem Details body. To protect a single endpoint, put
`dependencies=[Depends(reports_limit)]` on its route decorator.

The default key uses the client address from FastAPI's request scope. Pass
`key=your_key` to read another identity, such as a user ID already available
on `request.state`. A key callable receives `Request` and returns a string.
Choose a distinct `scope` for independent quotas. Reuse the same scope,
quota and shared backend for a budget shared across workers.

`MemoryStorage` keeps the budget in a single process. For shared budgets,
create an async backend through `limits` at application setup. For example,
install `redis` and use `RedisStorage(url, implementation="redispy")` with an
`async+redis://` URL. The application owns the backend and strategy.

## Rate-limit the whole app

For one policy across the application, register it as middleware.

```python
from papilio_api.fastapi.middleware import RateLimitMiddleware

app.add_middleware(RateLimitMiddleware, limit=reports_limit)
```

The middleware returns its own Problem Details response when a request is
rejected. Register request IDs, logging, and default headers after the
limiter if they should also see these early responses. FastAPI applies the
last registered middleware on the outside.
