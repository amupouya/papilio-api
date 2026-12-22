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
from papilio_api.val.pydantic import Mobile


class LoginIn(BaseIn):
    mobile: Mobile


class Auth(Controller):
    @post("/login")
    @rate_limit("5/minute")
    @rate_limit("10/hour", body=lambda data: data.mobile)
    async def login(self, data: LoginIn) -> dict[str, bool]:
        return {"accepted": True}


app = FastAPI(controllers=[Auth])
app.add_middleware(MemoryLimit, quota="60/minute")
```

With Litestar and msgspec the equivalent route is

```python
from litestar.params import JSONBody
from msgspec import Struct

from papilio_api.litestar import Litestar, post
from papilio_api.litestar.middleware import MemoryLimit
from papilio_api.ratelimit import rate_limit


class LoginIn(Struct):
    mobile: str


@post("/login")
@rate_limit("5/minute")
@rate_limit("10/hour", body=lambda data: data.mobile)
async def login(data: JSONBody[LoginIn]) -> dict[str, bool]:
    return {"accepted": True}


app = Litestar(route_handlers=[login], middleware=[MemoryLimit(quota="60/minute")])
```

The global quota runs before input validation. Decorators run in order after
validation and stop at the first rejection. An earlier check still counts if
a later check rejects the request. Use the default for the client address,
`body=` for the validated parameter named `data`, or `key=` for a synchronous
request selector such as `lambda request: request.user.id` after authentication.
Selectors return a string or integer. Use an annotated function for strict
type checking. Papilio hashes custom selector values before using them in key names.
This prevents plaintext identifiers in keys. Use an opaque identifier if
the value must also resist guessing.

String quotas on decorators use rolling windows. Pass a prepared backend
rule such as `backend.sliding("5/minute")` to change the algorithm.
The default scope uses the handler's qualified name, key source and decorator
position. Specify `scope=` for a stable or deliberately shared counter.
Decorated async handlers require the middleware. Missing middleware is a
configuration error. Native FastAPI `rate_limit=` keeps its existing behavior.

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
