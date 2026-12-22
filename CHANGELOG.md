# Changelog

## 0.1.5

- Use the same `@rate_limit` decorator on async FastAPI and Litestar endpoints.
  Stack independent limits by IP, request identity, or a field of the validated
  request body. Rejected requests return 429 with `Retry-After`.
- Configure `MemoryLimit` or `RedisLimit` once for the application. Omit the
  global quota to enable route limits alone. Existing middleware and FastAPI
  controller declarations remain available.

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
