<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-api/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-api/main/assets/logo-light.webp" width="540" alt="Papilio API">
  </picture>
  <h1>Papilio API</h1>
  <p>Typed HTTP tools for modular Python applications, powered by FastAPI and Litestar.</p>
  <p>Powered by <a href="https://fastapi.tiangolo.com/">FastAPI</a> and <a href="https://litestar.dev/">Litestar</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-api/blob/main/CHANGELOG.md"><img alt="Repository version 0.1.2" src="https://img.shields.io/badge/version-0.1.2-A600E8"></a>
    <a href="https://pypi.org/project/papilio-api/"><img alt="Published version on PyPI" src="https://img.shields.io/pypi/v/papilio-api?color=A600E8"></a>
    <a href="https://github.com/amupouya/papilio-api/actions/workflows/ci.yml"><img alt="CI status on main" src="https://github.com/amupouya/papilio-api/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="Papilio Telegram channel" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-api/"><img alt="Python 3.11–3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-api/blob/main/LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-api/blob/main/docs/README.md">Documentation</a> ·
    <a href="https://github.com/amupouya/papilio-api/releases">Releases</a> ·
    <a href="https://github.com/amupouya/papilio-api/blob/main/CHANGELOG.md">Changelog</a> ·
    <a href="https://github.com/amupouya/papilio-api/blob/main/README.fa.md">فارسی</a>
  </p>
</div>

Papilio API keeps feature controllers, their inputs, and their responses in the
modules that own them. Register the controllers at application startup and use
the routing, request types, and lifecycle of your chosen framework.

## Install and run

Choose one adapter in a Python 3.11–3.14 environment.

**FastAPI**

```bash
python -m pip install 'papilio-api[fastapi]' uvicorn
```

[Run the FastAPI quickstart](https://github.com/amupouya/papilio-api/blob/main/docs/fastapi/README.md)
to register a reports controller and try a GET request, an HTTP QUERY request,
and a Problem Details response.

**Litestar**

```bash
python -m pip install 'papilio-api[litestar]' uvicorn
```

[Run the Litestar quickstart](https://github.com/amupouya/papilio-api/blob/main/docs/litestar/README.md)
to register a native controller, validate a path parameter, and try the same
success and error responses.

## What you can use

| Capability | Tools |
| --- | --- |
| Controllers and validation | Feature-level controllers, typed native request parameters, and independently installable Pydantic and msgspec constraint types. |
| Responses and errors | Typed result and page models with metadata, dataclass/Pydantic/msgspec variants, and standard HTTP errors rendered as Problem Details. |
| List endpoints and HTTP behavior | Offset pagination, encrypted cursor links, ETags, deprecation and sunset headers, and bounded upload reads. |
| Framework integrations | Optional Dishka scopes, request IDs, native testing and security hooks, the Papilio FastAPI CLI, FastAPI rate limits and timing logs, and optional Litestar OpenTelemetry. |

Read the [documentation](https://github.com/amupouya/papilio-api/blob/main/docs/README.md)
for adapter-specific features and installation extras.

## Papilio ecosystem

| Project | Use it for |
| --- | --- |
| [Papilio DB](https://github.com/amupouya/papilio-db) | Relational database access, repositories, migrations, and scoped sessions. |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks) | Background jobs, scheduled work, and event consumers. |
| [Papilio Tools](https://github.com/amupouya/papilio-tools) | File I/O, settings, localization, and caching. |

[Release announcements on Telegram](https://t.me/papilio_framework)

## Contributing and license

See the [contributor guide](https://github.com/amupouya/papilio-api/blob/main/CONTRIBUTING.md)
for package checks and the [changelog](https://github.com/amupouya/papilio-api/blob/main/CHANGELOG.md)
for release details.

Papilio API is released under the [MIT license](https://github.com/amupouya/papilio-api/blob/main/LICENSE).
