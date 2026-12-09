import re
import sys
from importlib.metadata import version

import pytest

from papilio_api._cli.fastapi import main

pytest.importorskip("fastapi_cli")
pytest.importorskip("papilio_cli")


@pytest.mark.parametrize(
    ("arguments", "interactive", "mode", "status"),
    [
        (["dev", "--entrypoint", "app:api"], True, "development", 0),
        (["run", "--workers", "2"], True, "production", 0),
        (["run", "--help"], True, None, 0),
        (["run", "--entrypoint", "app:api"], False, None, 3),
    ],
)
def test_startup_presentation_preserves_native_cli(
    arguments: list[str],
    interactive: bool,
    mode: str | None,
    status: int,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def native() -> None:
        assert sys.argv[1:] == arguments
        print("Native FastAPI")
        raise SystemExit(status)

    monkeypatch.setattr("fastapi_cli.cli.main", native)
    monkeypatch.setattr(sys, "argv", ["papilio-fastapi", *arguments])
    monkeypatch.setattr(sys.stderr, "isatty", lambda: interactive)
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.delenv("NO_COLOR", raising=False)

    with pytest.raises(SystemExit) as exit_info:
        main()
    out, err = capsys.readouterr()
    assert exit_info.value.code == status
    assert out == "Native FastAPI\n"
    if mode is None:
        assert err == ""
    else:
        banner = re.sub(r"\x1b\[[0-9;]*m", "", err)
        assert banner.count("papilio-api") == 1
        assert f"Starting the {mode} server" in banner
        assert "FastAPI / Uvicorn" in banner
        assert version("papilio-api") in banner


def test_version_is_unstyled_and_independent_of_the_native_cli(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["papilio-fastapi", "--version"])
    main()
    out, err = capsys.readouterr()
    assert out == version("papilio-api") + "\n"
    assert err == ""
