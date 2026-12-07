from collections.abc import AsyncIterator
from typing import Protocol


class _Upload(Protocol):
    async def read(self, size: int, /) -> bytes: ...


async def iter_upload(file: _Upload, *, chunk_size: int = 64 * 1024) -> AsyncIterator[bytes]:
    """Read an upload from its current position in bounded chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    while chunk := await file.read(chunk_size):
        yield chunk
