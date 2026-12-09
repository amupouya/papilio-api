from collections.abc import Callable

import pytest

from papilio_api.ratelimit import Memory, Rule


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
@pytest.mark.parametrize("algorithm", [Memory.fixed, Memory.sliding, Memory.rolling])
async def test_local_windows(
    algorithm: Callable[[Memory, str], Rule],
) -> None:
    backend = Memory()
    rule = algorithm(backend, "2/minute")
    take = rule.prepare("orders")
    independent = rule.prepare("reports")
    other_process = algorithm(Memory(), "2/minute").prepare("orders")

    assert (await take("alice")).allowed
    assert (await take("alice")).allowed
    denied = await take("alice")
    assert not denied.allowed
    assert denied.limit == 2
    assert denied.remaining == 0
    assert 0 < denied.retry_after_ms <= 60_000
    assert (await take("bob")).allowed
    assert (await independent("alice")).allowed
    assert (await other_process("alice")).allowed


def test_bad_quota_fails_during_setup() -> None:
    with pytest.raises(ValueError, match="positive"):
        Memory().fixed("0/minute")
