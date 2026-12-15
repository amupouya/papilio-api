import sys
from importlib.metadata import version


def main() -> None:
    """Run the native FastAPI CLI with a shared Papilio startup banner."""
    arguments = sys.argv[1:]
    if arguments in (["-V"], ["--version"]):
        installed_version = version("papilio-api")
        print(installed_version)
        return

    try:
        from fastapi_cli.cli import main as run_fastapi
    except ModuleNotFoundError as error:
        if error.name not in {"fastapi", "fastapi_cli"}:
            raise
        print("papilio-fastapi: install papilio-api[fastapi-cli].", file=sys.stderr)
        raise SystemExit(2) from None

    if (
        arguments
        and arguments[0] in {"dev", "run"}
        and not {"-h", "--help"}.intersection(arguments[1:])
        and sys.stderr.isatty()
    ):
        try:
            from papilio_cli import show_banner
        except ModuleNotFoundError as error:
            if error.name != "papilio_cli":
                raise
            print("papilio-fastapi: install papilio-api[fastapi-cli].", file=sys.stderr)
            raise SystemExit(2) from None

        mode = "development" if arguments[0] == "dev" else "production"
        show_banner(
            "papilio-api",
            subtitle=f"Starting the {mode} server",
            details={"Runtime": "FastAPI / Uvicorn", "Version": version("papilio-api")},
        )

    run_fastapi()
