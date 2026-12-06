from tempfile import TemporaryFile

import pytest

from papilio_api.fastapi.files import iter_upload
from papilio_api.fastapi.inputs import UploadFile


@pytest.mark.anyio
async def test_iter_upload_reads_bounded_chunks_from_current_position() -> None:
    with TemporaryFile(mode="w+b") as source:
        source.write(b"0123456789")
        upload = UploadFile(source)
        await upload.seek(1)

        with pytest.raises(ValueError, match="chunk_size must be positive"):
            await anext(iter_upload(upload, chunk_size=0))

        chunks = [chunk async for chunk in iter_upload(upload, chunk_size=4)]

        assert chunks == [b"1234", b"5678", b"9"]
        assert not source.closed
