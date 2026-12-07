# Pagination metadata

Use `PagerMeta` when an endpoint has a total item count and needs to report page
counts and navigation. The application supplies the count and selected items,
and its own output model determines the JSON shape.

```python
from papilio_api.pagination import PagerMeta

pager = PagerMeta.from_total(page=2, per_page=20, total=41)
assert pager.total_pages == 3
assert pager.has_prev and pager.has_next
```

Pages start at `1`. `page` and `per_page` must be positive and `total` must be
non-negative. An empty result has zero pages. Navigation flags describe the
existence of the immediately previous and next pages. The endpoint chooses how
to respond when a requested page is past the end.

## Use it in a FastAPI response

Follow the [FastAPI quickstart](fastapi/README.md#install) to install the
development wheel and Uvicorn. Save this example as `app.py`.

```python
from dataclasses import dataclass

from papilio_api.fastapi import Controller, FastAPI, get
from papilio_api.pagination import PagerMeta


@dataclass
class ReportsOut:
    reports: list[str]
    pager: PagerMeta


class ReportsController(Controller):
    @get("/reports")
    async def list_reports(self) -> ReportsOut:
        pager = PagerMeta.from_total(page=1, per_page=1, total=2)
        return ReportsOut(reports=["daily"], pager=pager)


app = FastAPI(controllers=[ReportsController])
```

```bash
python -m uvicorn app:app
```

```bash
curl -sS http://127.0.0.1:8000/reports
```

The route returns HTTP 200 and FastAPI includes the metadata in its OpenAPI schema.

```json
{"reports":["daily"],"pager":{"total_items":2,"total_pages":2,"has_prev":false,"has_next":true}}
```

Use the [JSON response models](responses.md) for a reusable `data` and `meta`
shape with this pager or your own metadata type.
