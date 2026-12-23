# Changelog

## 0.2.1

- Add [search metadata](docs/search.md) for selections, ranges and sorting.
- Allow code-only validation and batch errors with request locations.
- Add indexed error conversion and `InvalidInputError.from_items`.

## 0.2.0

- Use `@rate_limit` on FastAPI and Litestar async handlers.
  Share quotas across controllers and routers with `limits=[...]`. Global,
  group and endpoint quotas apply together.
- Select a key from validated handler arguments. Controller and router
  keys receive the request. Counters use the chosen value directly.
- Group quotas by the registered path and endpoint quotas by HTTP method
  and path template, including router prefixes.
- **Breaking change** Replace FastAPI limit dependencies, route keywords
  and app-level strategy arguments with the shared decorator and one
  MemoryLimit or RedisLimit middleware. See the [migration guide](docs/rate-limit.md).

## 0.1.4

- Opt into a single JSON failure envelope with `error_handlers()` in FastAPI
  and Litestar. Native status codes and headers are preserved, and existing
  Problem Details integrations remain unchanged.
- Return completed items and typed item failures together with
  `PartialResult` in dataclass, Pydantic, and msgspec applications.

## 0.1.3

- Include a boolean `success` member in Papilio JSON response models and
  Problem Details without changing native HTTP status codes or response types.

## 0.1.2

- Select Memory or Redis quota algorithms on existing FastAPI route or
  controller declarations. Plain string quotas and native strategies still work.
- Add Memory and Redis middleware for FastAPI and Litestar, with shared rate-limit
  policies and optional Papilio Redis integration.
- Show the shared Papilio CLI banner for interactive FastAPI startup while
  preserving native FastAPI and Uvicorn options and logs.

## 0.1.1

- Add typed FastAPI OpenAPI metadata for contacts, licenses, tags, servers, and external documentation.

## 0.1.0

The first public release of Papilio API brings reusable HTTP tools to modular Python applications built on FastAPI or Litestar.

- Keep typed controllers in feature modules and register them at application startup.
- Use Problem Details for API errors and choose dataclass, Pydantic, or msgspec response models to match your framework.
- Add offset or protected cursor pagination, conditional requests with ETags, route deprecation, and streaming uploads.
- Compose request-scoped Dishka dependencies and use native security, middleware, and CLI tools. FastAPI also includes HTTP QUERY routing, request timing, and optional per-route rate limits.

**FastAPI**

```bash
python -m pip install 'papilio-api[fastapi]' uvicorn
```

**Litestar**

```bash
python -m pip install 'papilio-api[litestar]' uvicorn
```

Requires Python 3.11–3.14. Released under the MIT license by [Pouya](https://github.com/amupouya).
