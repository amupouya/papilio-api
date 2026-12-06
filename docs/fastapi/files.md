# Files and streaming with FastAPI

Install the FastAPI adapter using the [quickstart](README.md), then install
FastAPI's multipart dependency in the application environment.

```bash
python -m pip install python-multipart
```

Save this app as `files_app.py`.

```python
from papilio_api.fastapi import Controller, FastAPI, post
from papilio_api.fastapi.files import StreamingResponse, iter_upload
from papilio_api.fastapi.inputs import UploadFile


class FilesController(Controller):
    @post("/files/echo")
    async def echo(self, file: UploadFile) -> StreamingResponse:
        chunks = iter_upload(file)
        return StreamingResponse(chunks, media_type="application/octet-stream")


app = FastAPI(controllers=[FilesController])
```

```bash
python -m uvicorn files_app:app
```

```bash
printf 'Papilio API\n' > sample.txt
curl -F 'file=@sample.txt' http://127.0.0.1:8000/files/echo
```

The response contains the original file bytes, `Papilio API` followed by a
newline. FastAPI buffers the multipart upload in a spooled temporary file.
`iter_upload()` reads from its current position in chunks of at most 64 KiB.
Pass `chunk_size` to change the maximum read size. FastAPI owns the request's
uploaded file and closes it after the response.

Use the native `FileResponse` from the same package for a file already present
on the server. Use `Request.stream()` on a raw request body when the client
sends bytes directly.
