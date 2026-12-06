from collections.abc import AsyncIterator

from .._native import UploadFile


async def iter_upload(file: UploadFile, *, chunk_size: int = 64 * 1024) -> AsyncIterator[bytes]:
    """Read an upload from its current position in bounded chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    while chunk := await file.read(chunk_size):
        yield chunk
