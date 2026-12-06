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

Use `BaseIn` for JSON bodies. Both model bases ignore undeclared fields by
default. Set `extra="forbid"` on a subclass to reject extras. Import `Field`
from `papilio_api.fastapi` when you need a Pydantic field option such as an alias.

## Filters with dynamic names

Use `FilterQuery()` on an endpoint to read a Laravel-style `filters` group
alongside the ordinary fields in its query model. Save this as `products_app.py`.

```python
from papilio_api.fastapi import BaseQry, Controller, FastAPI, Field, FilterQuery, get


class ProductsQry(BaseQry):
    page: int = 1
    filters: dict[str, str | list[str]] = Field(default_factory=dict)


class ProductsController(Controller):
    @get("/products")
    async def products(self, params: ProductsQry = FilterQuery()) -> ProductsQry:
        return params


app = FastAPI(controllers=[ProductsController])
```

```bash
python -m uvicorn products_app:app
```

```bash
curl --globoff 'http://127.0.0.1:8000/products?page=2&filters[color][]=blue&filters[color][]=black&filters[size]=42'
```

The response is HTTP 200 with
`{"page":2,"filters":{"color":["blue","black"],"size":"42"}}`. Empty brackets
send a list even when the key occurs once. The model's default supplies an
empty dictionary when the group is absent. To use `filter[color]`, write
`FilterQuery("filter")` and give the model field the validation alias `filter`.
