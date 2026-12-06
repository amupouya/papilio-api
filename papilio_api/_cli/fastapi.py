import sys
from importlib.metadata import version
from os import environ


def main() -> None:
    """Run the native FastAPI CLI with a Papilio startup title."""
    arguments = sys.argv[1:]
    if arguments in (["-V"], ["--version"]):
        print(version("papilio-api"))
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
        from rich.console import Console
        from rich.text import Text

        title = Text("Papilio API ", style="bold bright_cyan")
        title.append(version("papilio-api"), style="dim")
        plain = bool(environ.get("NO_COLOR")) or environ.get("TERM") == "dumb"
        console = Console(stderr=True, color_system=None if plain else "auto")
        console.print(title)

    run_fastapi()
