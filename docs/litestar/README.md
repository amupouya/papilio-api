# Litestar quickstart

Define feature controllers using Litestar's native decorators and register the
classes at application startup. Choose the [response models](../responses.md)
and [validation types](../validation.md) that match each endpoint's model engine.

## Install

Build the development wheel using the [contributor commands](../../CONTRIBUTING.md).
Then install the Litestar extra and Uvicorn in the environment where you run the app.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[litestar]' uvicorn
```

## Declare and register a controller

Save this example as `app.py`. In a modular project, put the controller and its
models in the reporting module and register the class from the app module.

```python
from dataclasses import dataclass
from typing import Annotated

from papilio_api.errors import NotFoundError
from papilio_api.litestar import Controller, Litestar, get, problem_handlers
from papilio_api.litestar.inputs import PathParameter


@dataclass
class Report:
    id: int


class ReportsController(Controller):
    path = "/reports"

    @get("/{report_id:int}")
    async def detail(self, report_id: Annotated[int, PathParameter(gt=0)]) -> Report:
        if report_id != 1:
            raise NotFoundError("Report was not found.", code="report_not_found")
        return Report(id=report_id)


app = Litestar(
    route_handlers=[ReportsController],
    exception_handlers=problem_handlers(validation=True),
)
```

```bash
python -m uvicorn app:app
curl -i http://127.0.0.1:8000/reports/1
curl -i http://127.0.0.1:8000/reports/0
curl -i http://127.0.0.1:8000/reports/2
```

The requests return `200` with `{"id":1}`, `400` with a validation problem,
and `404` with `application/problem+json`. OpenAPI includes the positive path
constraint. Use `PathParameter`, `QueryParameter`, or `HeaderParameter` to set
constraints on native handler parameters. Use `JSONBody[Model]` for typed JSON
input with dataclasses, msgspec structs, or an installed Pydantic model.
Put scalar bounds on the native parameter marker. In Litestar 2.25, placing a
model-engine alias inside `FromPath[...]` can leave its bounds unapplied.

## Native CLI and HTTP methods

For Litestar's CLI, install the `litestar-cli` extra and run
`litestar --app app:app run --reload` in development. Run
`litestar --app app:app run` without reload in a deployed process.

Use the native `route()` decorator for methods such as `OPTIONS`. Litestar
2.25 does not register the HTTP `QUERY` method. Keep URL filters on GET and
use a POST search endpoint when the input needs a request body.

Continue with [list requests and pagination](pagination.md), [Dishka](dishka.md),
[HTTP tools](http-tools.md), [security](security.md), and
[testing and operations](operations.md).
