# FastAPI middleware

Select the Papilio tools you need and register them with FastAPI.

| Tool | Use |
| --- | --- |
| [`RequestLoggingMiddleware`](logging.md) | Record timing alongside Uvicorn access logs. |
| [`RequestIDMiddleware`](request-id.md) | Share a request ID in application state, the response, and timing logs. |
| `ResponseHeadersMiddleware` | Add response header defaults. |
| [`rate_limit`](#rate-limit-a-controller) | Give a controller a shared quota or a handler its own quota. |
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

Install `papilio-api[fastapi-rate-limit]`. Add a shared quota to the
controller and a separate quota to a method. Both apply.

```python
from papilio_api.fastapi import Controller, FastAPI, Router, get
from papilio_api.fastapi.middleware import MemoryLimit
from papilio_api.ratelimit import rate_limit


class Reports(Controller):
    limits = [rate_limit("30/minute")]
    path = "/reports"

    @get("/{item}")
    @rate_limit("5/minute")
    async def detail(self, item: int) -> int:
        return item


router = Router(prefix="/exports", limits=[rate_limit("10/minute")])


@router.get("/recent")
async def recent() -> list[int]:
    return []


app = FastAPI(controllers=[Reports])
app.include_router(router)
app.add_middleware(MemoryLimit, quota="60/minute")
```

See [rate limits](../rate-limit.md) for keys, shared scopes and Redis.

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
another algorithm.

The middleware returns Problem Details by default, or the JSON error envelope
when the app uses [`error_handlers()`](../errors.md#use-the-json-error-envelope). Register request IDs, logging, and default headers after the
limiter if they should also see these early responses. FastAPI applies the
last registered middleware on the outside.
