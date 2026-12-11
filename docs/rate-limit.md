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
