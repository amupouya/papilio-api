# Query models

Install the FastAPI adapter using the [quickstart](README.md). Group URL query
parameters in a `BaseQry` model and pass it to the native `Query()` parameter.
Save this example as `query_app.py`.

```python
from papilio_api.fastapi import BaseQry, Controller, FastAPI, Query, get
from papilio_api.val import pydantic as val


class ReportsQry(BaseQry):
    ids: val.Ids
    per_page: val.PerPage = 20


class ReportsController(Controller):
    @get("/reports")
    async def reports(self, params: ReportsQry = Query()) -> ReportsQry:
        return params


app = FastAPI(controllers=[ReportsController])
```

```bash
python -m uvicorn query_app:app
```

```bash
curl 'http://127.0.0.1:8000/reports?ids=1&ids=2&per_page=25'
```

The response is HTTP 200 with `{"ids":[1,2],"per_page":25}`. Repeat the field
name to send multiple values. FastAPI derives each parameter name from the model
and lists the fields in `/docs`.

## Configure input models

Use `BaseIn` for JSON bodies. Both model bases ignore undeclared fields by
default. Set Pydantic options on the model to change this policy.

```python
from papilio_api.fastapi.inputs import BaseQry, ConfigDict, Field


class TeamQry(BaseQry):
    model_config = ConfigDict(extra="forbid")

    team: str = Field(alias="team-name")
```

In the example app, use `TeamQry` for the `Query()` parameter to accept
`?team-name=sales` and return HTTP 422 for undeclared parameters.

Import native FastAPI request markers from `papilio_api.fastapi.inputs` when
a route needs an explicit source. It exposes `Path`, `Query`, `Header`,
`Cookie`, `Body`, `Form`, `File`, and `UploadFile`. Install `python-multipart`
in the application environment when registering form or file routes.
