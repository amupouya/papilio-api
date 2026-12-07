# Run FastAPI from the command line

Build the development wheel using the [contributor commands](../../CONTRIBUTING.md)
and install the CLI extra.

```bash
python -m pip install './dist/papilio_api-0.1.0.dev0-py3-none-any.whl[fastapi-cli]'
```

From the [quickstart application's directory](README.md), run the app with
development reload.

```bash
papilio-fastapi dev --entrypoint app:app
```

For a production run, use the native `run` command.

```bash
papilio-fastapi run --entrypoint app:app
```

Both commands accept [FastAPI CLI's native options](https://fastapi.tiangolo.com/fastapi-cli/).
The startup output shows the server and documentation URLs. In an interactive
terminal, Papilio prints its version title to stderr before the native output.
Run `papilio-fastapi --version` to print the installed Papilio API version.

Use the [request logging middleware](logging.md) to add Papilio timing records
alongside the native Uvicorn access log.
