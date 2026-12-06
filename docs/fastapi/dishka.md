# Dishka with FastAPI

Build the development wheel using the [contributor commands](../../CONTRIBUTING.md)
and install the FastAPI Dishka extra in the application environment.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[fastapi-dishka]' uvicorn
```

Select `DishkaRoute` on controllers that use `FromDishka`. Register the
container at application composition and close it in the application's
lifespan. Save this app as `dishka_app.py`.

```python
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from dishka import Provider, Scope, make_async_container
from papilio_api.fastapi import Controller, FastAPI, get
from papilio_api.fastapi.dependencies.dishka import DishkaRoute, FromDishka, setup_dishka


class Reporter:
    def summary(self) -> str:
        return "ready"


class ReportsController(Controller):
    route_class = DishkaRoute

    @get("/reports")
    async def reports(self, reporter: FromDishka[Reporter]) -> dict[str, str]:
        return {"report": reporter.summary()}


provider = Provider()
provider.provide(Reporter, scope=Scope.REQUEST)
container = make_async_container(provider)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    try:
        yield
    finally:
        await container.close()


app = FastAPI(controllers=[ReportsController], lifespan=lifespan)
setup_dishka(container, app)
```

```bash
python -m uvicorn dishka_app:app
```

```bash
curl http://127.0.0.1:8000/reports
```

The response is HTTP 200 with `{"report":"ready"}`. Dishka creates and closes
the request scope through its native middleware. For synchronous handlers and
a container created with `make_container()`, use `DishkaSyncRoute` and call
`container.close()` at application shutdown.

See the [Dishka FastAPI guide](https://dishka.readthedocs.io/en/stable/integrations/fastapi.html)
for native provider and injection options.
