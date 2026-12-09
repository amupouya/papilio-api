# Contributing to Papilio API

## Set up the checkout

Use Python 3.11 through 3.14. Run these commands from the repository root.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade 'pip>=25.1'
.venv/bin/python -m pip install --group dev '.[fastapi-cli,fastapi-cursor,fastapi-dishka,fastapi-rate-limit,litestar-cursor,litestar-dishka]'
```

Open the checkout as its own workspace when using VS Code. Select this checkout's
`.venv` with **Python: Select Interpreter** so Pylance can resolve the extras.

## Verify a change

```bash
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/pyright
.venv/bin/python -m pytest
.venv/bin/python -m build
.venv/bin/python -m twine check --strict dist/*
```

Verify the wheel in a fresh environment. Replace `<wheel>` with the wheel
path printed by the build.

```bash
wheel_env="$(mktemp -d)"
python3 -m venv "$wheel_env"
"$wheel_env/bin/python" -m pip install --no-index "<wheel>"
"$wheel_env/bin/python" -I -c 'import papilio_api; print(papilio_api.__name__)'
```

The command prints `papilio_api`. The isolated interpreter resolves the import
from the installed wheel.

## Test the observable contract

Put unit tests beside the corresponding capability in the test tree. Use
native framework integration tests for request parsing, response rendering,
OpenAPI, middleware order, and dependency cleanup wherever a feature depends on
those behaviors. Verify each integration with its selected dependencies.

## Release a version

Set the version in `pyproject.toml` and add a matching section to
`CHANGELOG.md`. After checks pass on the release commit, push its
`v<version>` tag and run the [CI workflow](https://github.com/amupouya/papilio-api/actions/workflows/ci.yml)
for that tag with `publish` enabled.

The workflow checks the tag against the distribution, tests the wheel on all
supported Python versions, and uploads the verified files to PyPI and GitHub
Releases. PyPI uses a Trusted Publisher for `ci.yml` in the `pypi` environment.
With `announce=true`, Papilio Relay announces the GitHub release using the repository's
`TELEGRAM_BOT_TOKEN` secret and `TELEGRAM_CHANNEL` and
`PAPILIO_RELAY_PROJECTS` variables.
