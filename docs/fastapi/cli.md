# Run FastAPI from the command line

Install the CLI extra.

```bash
python -m pip install 'papilio-api[fastapi-cli]'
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
terminal, the shared Papilio CLI banner prints the project identity, run
mode, and installed version to stderr before the native server output.
FastAPI and Uvicorn continue to own access and lifecycle logging.
Run `papilio-fastapi --version` to print the installed Papilio API version.

Use the [request logging middleware](logging.md) to add Papilio timing records
alongside the native Uvicorn access log.
