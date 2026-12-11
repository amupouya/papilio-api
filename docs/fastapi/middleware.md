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

Install the rate-limit extra with the CLI.

```bash
python -m pip install 'papilio-api[fastapi-cli,fastapi-rate-limit]'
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

A string quota still uses a fixed window in local memory. Select another
algorithm or a shared Redis or Valkey quota on the same decorator. Install
`papilio-api[fastapi-rate-limit,rate-limit-redis]` for Redis rules. Define
`db` with the application's existing Papilio Redis client.

```python
from papilio_api.ratelimit import Memory
from papilio_api.ratelimit.redis import Redis

local = Memory()
shared = Redis(db, prefix="reports:prod")


class Reports(Controller):
    @get("/reports", rate_limit=local.rolling("5/minute"))
    async def reports(self) -> list[str]:
        return ["daily"]

    @post("/export", rate_limit=shared.token("10/minute", burst=2))
    async def export(self) -> dict[str, str]:
        return {"status": "queued"}


app = FastAPI(controllers=[Reports])
```

A rule on a controller is shared by the handlers that inherit it. A rule on
a route overrides it, even when both use different backends. Choose distinct
Redis prefixes for independent applications or environments on one server.
The application owns the client lifecycle. A connection error is not a
quota denial. The existing `rate_limit_strategy=` option remains available
for code that supplies an async `limits` strategy.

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

For a prepared rule, use `RateLimit(shared.sliding("5/minute"), scope="reports")`
instead. The `Depends` declaration is the same.

## Rate-limit the whole app

For one policy across the application, use the memory middleware or the
Redis middleware. This is separate from route and controller quotas.

```python
from papilio_api.fastapi.middleware import MemoryLimit, RedisLimit

app.add_middleware(MemoryLimit, quota="60/minute")
# Or, to share a quota across workers:
# app.add_middleware(RedisLimit, quota="60/minute", db=db, prefix="reports:prod")
```

Pass a Redis rule such as `shared.sliding("60/minute")` as `quota=` to use
another algorithm. `RateLimitMiddleware(limit=reports_limit)` still works.

The middleware returns Problem Details by default, or the JSON error envelope
when the app uses [`error_handlers()`](../errors.md#use-the-json-error-envelope). Register request IDs, logging, and default headers after the
limiter if they should also see these early responses. FastAPI applies the
last registered middleware on the outside.
