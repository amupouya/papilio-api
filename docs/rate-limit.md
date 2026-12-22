# Rate limits

Use `papilio_api.ratelimit.Memory` for quotas local to one process. For a quota
shared by multiple workers, use `papilio_api.ratelimit.redis.Redis` with an async
Papilio Redis client owned by the application. Redis and Valkey use the same
integration. No separate rate-limit package is required.

| Rule | Memory | Redis | Behavior |
| --- | --- | --- | --- |
| `fixed("60/minute")` | Yes | Yes | One quota in a fixed window |
| `sliding("60/minute")` | Yes | Yes | Approximate rolling count |
| `rolling("60/minute")` | Yes | Yes | Exact rolling admission |
| `token("60/minute", burst=10)` | — | Yes | Continuous refill and an explicit burst |
| `multi("5/second", "1000/hour")` | — | Yes | Atomically enforce multiple fixed quotas |

Prepare a rule once per route, controller, or middleware registration. The
framework picks the scope for controller routing. Redis shares a quota only
when the deployment, prefix, scope, algorithm, quota, and identity match.
Denied responses preserve `Retry-After` and use Problem Details by default.
Apps using [`error_handlers()`](errors.md#use-the-json-error-envelope) receive
the JSON error envelope instead. Multi-window limits
report the blocking retry time without inventing a single remaining quota.
Backend errors propagate without retry or fallback by the rate limiter.

## Limit an endpoint

Install one middleware per app. In FastAPI, use
`app.add_middleware(MemoryLimit, quota="60/minute")` from
`papilio_api.fastapi.middleware`. In Litestar, use
`middleware=[MemoryLimit(quota="60/minute")]` from
`papilio_api.litestar.middleware`. For shared quotas use the same adapter's
`RedisLimit` with `db=client` and a deployment-specific `prefix`. Omit
`quota` to enforce only endpoint limits.

Use the same decorator below the native route declaration in both frameworks.
This FastAPI controller uses the validated `data` argument directly.

```python
from papilio_api.fastapi import BaseIn, Controller, FastAPI, post
from papilio_api.fastapi.middleware import MemoryLimit
from papilio_api.ratelimit import rate_limit


class ExportIn(BaseIn):
    project: str


class Exports(Controller):
    limits = [rate_limit("30/minute")]
    path = "/reports"

    @post("/export")
    @rate_limit("5/minute")
    @rate_limit("10/hour", key=lambda _, data: data.project)
    async def export(self, data: ExportIn) -> dict[str, bool]:
        return {"accepted": True}


app = FastAPI(controllers=[Exports])
app.add_middleware(MemoryLimit, quota="60/minute")
```

With Litestar and msgspec the equivalent route is

```python
from litestar.params import JSONBody
from msgspec import Struct

from papilio_api.litestar import Litestar, post
from papilio_api.litestar.middleware import MemoryLimit
from papilio_api.ratelimit import rate_limit


class ExportIn(Struct):
    project: str


@post("/export")
@rate_limit("5/minute")
@rate_limit("10/hour", key=lambda data: data.project)
async def export(data: JSONBody[ExportIn]) -> dict[str, bool]:
    return {"accepted": True}


app = Litestar(route_handlers=[export], middleware=[MemoryLimit(quota="60/minute")])
```

## Scope and key

The application checks the global quota first. A router or controller
shares a counter across its routes. Each handler can add independent quotas.
Checks stop at the first rejection. Earlier admissions still count.
The handler decorator runs after validation. Group checks run in the
FastAPI endpoint wrapper or the Litestar middleware.

The default identity is the client IP. A handler's synchronous `key`
receives the same positional and keyword arguments as the handler, including
`self` on methods. Match keyword names and use `**kwargs` for unused
dependencies. A group or application key receives the request. Select
identities available at that stage. The backend uses the string form of
the result directly. Avoid sensitive values in Redis keys.

The default scope combines the HTTP method and registered path template.
For example, `GET /v1/reports/1` and `GET /v1/reports/2` share a quota
on `GET:/v1/reports/{item}`. A controller or router uses its full prefix.
Stacked checks have separate slots. Use the same explicit `scope` and
quota to share a counter deliberately across handlers.

String quotas on decorators use rolling windows. Pass a prepared rule such
as `backend.sliding("5/minute")` to change the algorithm. The middleware
is required even when you only set per-route limits.

## Migration from 0.1

Replace the FastAPI route keyword with `@rate_limit(...)` on the handler.
Use the class variable `limits = [rate_limit(...)]` on controllers and
pass `limits=[rate_limit(...)]` to routers.
Install one middleware and supply a rule or selector on the declaration
instead of passing a strategy or key to the application constructor.

## FastAPI

Install `papilio-api[fastapi-rate-limit]`, or add `rate-limit-redis` for Redis.
See the [FastAPI middleware guide](fastapi/middleware.md) for controller, route,
router, and whole-app examples.

## Litestar

Install `papilio-api[litestar-rate-limit]`, or add `rate-limit-redis` for Redis.
Choose one middleware when creating the app.

```python
from papilio_api.litestar import Litestar, get
from papilio_api.litestar.middleware import MemoryLimit


@get("/reports")
async def reports() -> list[str]:
    return ["daily"]


app = Litestar(route_handlers=[reports], middleware=[MemoryLimit(quota="60/minute")])
```

For Redis, replace the middleware with
`RedisLimit(quota="60/minute", db=db, prefix="reports:prod")`, where `db` is the
client owned by the application. To select a different algorithm, pass a rule
such as `RedisLimit(quota=shared.rolling("60/minute"))` instead. The framework's
native `RateLimitConfig` remains available.
