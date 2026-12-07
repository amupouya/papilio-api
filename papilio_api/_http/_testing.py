from collections.abc import Mapping
from typing import Protocol


class TestResponse(Protocol):
    @property
    def status_code(self) -> int: ...

    @property
    def headers(self) -> Mapping[str, str]: ...

    @property
    def content(self) -> bytes: ...


def assert_headers(response: TestResponse, expected: Mapping[str, str]) -> None:
    """Assert the listed response headers and their values."""
    for name, value in expected.items():
        actual = response.headers.get(name)
        if actual != value:
            raise AssertionError(f"Expected header {name!r} to be {value!r}, got {actual!r}.")


def assert_json_response(response: TestResponse, *, status_code: int, media_type: str) -> bytes:
    if response.status_code != status_code:
        raise AssertionError(f"Expected HTTP {status_code}, got {response.status_code}.")
    actual_type = response.headers.get("Content-Type", "").partition(";")[0].strip().lower()
    if actual_type != media_type:
        raise AssertionError(f"Expected Content-Type {media_type!r}, got {actual_type!r}.")
    return response.content
