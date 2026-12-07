# FastAPI quickstart

Use a controller per feature and put application assembly in a separate module.
This quickstart uses the development wheel built from the checkout.

## Install

Build the wheel with the [contributor commands](../../CONTRIBUTING.md). In the
environment where you want to run the example, install that wheel with the
FastAPI extra and Uvicorn.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[fastapi]' uvicorn
```

## Declare the controller

Save this as `reports.py`.

```python
from dataclasses import dataclass

from papilio_api.val import pydantic as val
from papilio_api.errors import NotFoundError
from papilio_api.fastapi import Controller, get, query


@dataclass
class Report:
    id: val.PositiveInt


class ReportsController(Controller):
    path = "/reports"
    tags = ("reports",)

    @get("/{report_id}")
    async def read(self, report_id: val.PositiveInt) -> Report:
        if report_id != 1:
            raise NotFoundError("Report was not found.")
        return Report(id=report_id)

    @query("/search")
    async def search(self, filters: Report) -> list[Report]:
        if filters.id == 1:
            return [Report(id=1)]
        return []
```

The app creates the controller when it registers the class. Store per-request
data in method arguments and FastAPI dependencies. The route decorators accept
native FastAPI options. Use `head` and `options` for explicit HEAD and OPTIONS
routes, `api_route` for any other method, and `Router.query` to add QUERY
handlers to a standalone router.

## Compose and run

Save this as `app.py` next to `reports.py`.

```python
from papilio_api.fastapi import FastAPI, problem_handlers

from reports import ReportsController

handlers = problem_handlers()
app = FastAPI(controllers=[ReportsController], exception_handlers=handlers)
```

```bash
python -m uvicorn app:app
```

```bash
curl -i http://127.0.0.1:8000/reports/1
curl -i http://127.0.0.1:8000/reports/2
curl -i -X QUERY http://127.0.0.1:8000/reports/search \
  -H 'Content-Type: application/json' --data '{"id":1}'
```

- The first request returns HTTP 200 and `{"id":1}`.
- The second returns HTTP 404 with `application/problem+json`.
- QUERY returns HTTP 200 and `[{"id":1}]`. Use QUERY for read-only operations.

Visit `/docs` for the GET route. QUERY defaults to omission from generated
OpenAPI because FastAPI 0.165.2 generates an OpenAPI 3.1 schema without the
QUERY request body. The route can be called directly over HTTP.

See [query models](query.md) for typed URL parameters and repeated keys.

## Dependencies and request streams

Use the native `Depends` marker on controller parameters. Add this controller to
the app's `controllers` list to serve `GET /reports/format/default`.

```python
from typing import Annotated

from papilio_api.fastapi import Controller, Depends, get


def report_format() -> str:
    return "summary"


class FormatController(Controller):
    @get("/reports/format/default")
    async def default_format(self, name: Annotated[str, Depends(report_format)]) -> str:
        return name
```

FastAPI resolves the dependency and returns `"summary"` as JSON.

Use `Request` from `papilio_api.fastapi.inputs` to consume a raw request body
with `async for chunk in request.stream()`. Use `UploadFile` for files sent
as multipart form data.

Continue with [FastAPI responses](responses.md), [JSON response models](../responses.md),
[pagination metadata](../pagination.md), [conditional requests](conditional.md),
[route versions and lifecycle](lifecycle.md), [testing and operations](operations.md),
[file streaming](files.md), [request logging](logging.md), [request IDs](request-id.md),
[request validation and write routes](validation.md), [OpenAPI error responses](openapi.md),
[middleware](middleware.md), [authentication](authentication.md), [authorization](authorization.md),
[Dishka injection](dishka.md), or the [Papilio FastAPI CLI](cli.md).
