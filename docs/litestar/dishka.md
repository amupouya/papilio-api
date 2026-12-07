# Dishka in Litestar

Use the native Dishka integration when a feature needs request-scoped services.
Build the development wheel using the [contributor commands](../../CONTRIBUTING.md)
and install the optional extra.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[litestar-dishka]' uvicorn
```

Save this example as `app.py`. Controllers can live in their own modules.

```python
from dishka import Provider, Scope, make_async_container, provide

from papilio_api.litestar import Controller, Litestar, get
from papilio_api.litestar.dependencies.dishka import FromDishka, inject, setup_dishka


class ReportsService:
    def title(self) -> str:
        return "Weekly"


class ReportsProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def reports(self) -> ReportsService:
        return ReportsService()


class ReportsController(Controller):
    path = "/reports"

    @get("")
    @inject
    async def list_reports(self, reports: FromDishka[ReportsService]) -> dict[str, str]:
        return {"title": reports.title()}


container = make_async_container(ReportsProvider())
app = Litestar(route_handlers=[ReportsController], on_shutdown=[container.close])
setup_dishka(container=container, app=app)
```

```bash
python -m uvicorn app:app
curl -sS http://127.0.0.1:8000/reports
```

The route returns `{"title":"Weekly"}`. The integration owns the request
scope and closes it at the end of each request. The application owns the
root container and closes it at shutdown. Use the native `DishkaRouter` if the
module chooses automatic injection across a router.
