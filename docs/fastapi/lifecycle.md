# Route versions and lifecycle

Define the module's controllers with their resource paths. At startup,
`include_controller()` registers a controller under an optional version prefix.
`deprecated=True` marks its operations in OpenAPI. Use `deprecated_route()`
to prepare the HTTP headers for a route or a group of routes.

Follow the [FastAPI quickstart](README.md#install) to install the development
wheel and Uvicorn. Save this example as `app.py`.

```python
from datetime import UTC, datetime

from papilio_api.fastapi import Controller, FastAPI, get
from papilio_api.fastapi.lifecycle import deprecated_route


class ReportsV1(Controller):
    path = "/reports"

    @get("/{report_id}", name="reports:v1:detail")
    async def detail(self, report_id: int) -> dict[str, int]:
        return {"id": report_id}


class ReportsV2(Controller):
    path = "/reports"

    @get("/{report_id}", name="reports:v2:detail")
    async def detail(self, report_id: int) -> dict[str, int | str]:
        return {"id": report_id, "title": "Weekly"}


legacy = deprecated_route(
    since=datetime(2027, 1, 1, tzinfo=UTC),
    sunset=datetime(2027, 4, 1, tzinfo=UTC),
    migration_url="https://api.example.com/guides/reports-v2",
)

app = FastAPI()
app.include_controller(ReportsV1, prefix="/v1", deprecated=True, route_class=legacy)
app.include_controller(ReportsV2, prefix="/v2")
```

```bash
python -m uvicorn app:app
```

```bash
curl -i http://127.0.0.1:8000/v1/reports/42
curl -i http://127.0.0.1:8000/v2/reports/42
```

The V1 operation returns `200` with the original response body and these headers:

```http
Deprecation: @1798761600
Sunset: Thu, 01 Apr 2027 00:00:00 GMT
Link: <https://api.example.com/guides/reports-v2>; rel="deprecation"
```

V2 returns `200` with the current response body. FastAPI marks the V1
operation as deprecated in `/docs` and `/openapi.json`.

## Set the policy where routes are declared

- **One controller.** Set `deprecated = True` and `route_class = legacy` on the
  class. Register it with `include_controller(ControllerClass, prefix="/v1")`,
  or pass it to `FastAPI(controllers=[ControllerClass])` if the version is
  already part of the controller's path.
- **One controller method.** Pass `deprecated=True, route_class_override=legacy`
  to its decorator. `route_class_override` selects the class for that method
  when the controller has its own default.
- **One Router.** Create `Router(deprecated=True, route_class=legacy)`, declare
  methods on it, then register it with native `include_router()`. The app can
  supply `prefix` and `deprecated` when it includes the router. The route class
  comes from the router that declared the handlers.

`since` takes a timezone-aware datetime. Pass `sunset` to announce a planned
retirement at or after `since`. The application deployment controls when the
route is removed. `migration_url` is an optional URI reference to the migration
guide. The helper adds its migration link alongside any existing `Link` values.

The route class applies the headers to responses returned by the route,
including `204`, `304`, and streaming responses. To compose it with a Dishka
route class, pass `base=DishkaRoute` or `base=DishkaSyncRoute` to the factory.

[Deprecation and migration links](https://www.rfc-editor.org/rfc/rfc9745.html)
and [Sunset](https://www.rfc-editor.org/rfc/rfc8594.html) define the HTTP fields.
