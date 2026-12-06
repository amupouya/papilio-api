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

Declare a `FilterQuery()` field on a `BaseQry` model for bracketed keys on GET
requests. Group filters and ordinary parameters in the same model. Save this
example as `products_app.py`.

```python
from papilio_api.fastapi import BaseQry, Controller, FastAPI, FilterQuery, Query, get


class ProductsQry(BaseQry):
    page: int = 1
    filters: dict[str, str | list[str]] = FilterQuery(alias="filter")


class ProductsController(Controller):
    @get("/products")
    async def products(self, params: ProductsQry = Query()) -> ProductsQry:
        return params


app = FastAPI(controllers=[ProductsController])
```

```bash
python -m uvicorn products_app:app
```

```bash
curl 'http://127.0.0.1:8000/products?page=2&filter%5Bcolor%5D%5B%5D=blue&filter%5Bcolor%5D%5B%5D=black&filter%5Bsize%5D=42'
```

The response is HTTP 200 with
`{"page":2,"filters":{"color":["blue","black"],"size":"42"}}`. Empty brackets
send a list, including when it contains one value. A missing filter group
defaults to an empty dictionary. The field name is the URL key by default.
FastAPI lists the filter field as an object in OpenAPI. Use the bracketed URL
syntax to send dynamic keys and lists.
