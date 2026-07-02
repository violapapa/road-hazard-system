from io import BytesIO
from pathlib import Path

import pytest

from app.application.exceptions import FileValidationError
from app.application.services import FileValidator
from app.infrastructure.storage import LocalFileStorage

MAX_VIDEO_BYTES = 500 * 1024 * 1024


class MemoryUpload:
    def __init__(self, filename: str, content: bytes) -> None:
        self.filename = filename
        self.content_type = "application/octet-stream"
        self._stream = BytesIO(content)

    async def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)


def test_video_size_accepts_exactly_500_mib_and_rejects_one_byte_more() -> None:
    validator = FileValidator(MAX_VIDEO_BYTES, 50 * 1024 * 1024)

    validator.validate_video_size(MAX_VIDEO_BYTES)

    with pytest.raises(FileValidationError):
        validator.validate_video_size(MAX_VIDEO_BYTES + 1)


@pytest.mark.parametrize("filename", ["video.avi", "video.mp4.exe", None])
def test_video_filename_requires_mp4(filename: str | None) -> None:
    validator = FileValidator(MAX_VIDEO_BYTES, 50 * 1024 * 1024)

    with pytest.raises(FileValidationError):
        validator.validate_video_filename(filename)


async def test_local_storage_writes_atomically_and_removes_requested_file(
    tmp_path: Path,
) -> None:
    validator = FileValidator(MAX_VIDEO_BYTES, 50 * 1024 * 1024)
    storage = LocalFileStorage(tmp_path, validator, chunk_size=8)
    content = b"\x00\x00\x00\x18ftypmp42" + b"road-video"

    stored = await storage.save_video(MemoryUpload("trip.MP4", content))

    target = tmp_path / stored.path
    assert target.read_bytes() == content
    assert stored.size_bytes == len(content)
    assert not list(tmp_path.rglob("*.part"))

    await storage.delete(stored.path)
    assert not target.exists()


async def test_storage_rejects_spoofed_mp4_and_invalid_gpx(tmp_path: Path) -> None:
    validator = FileValidator(MAX_VIDEO_BYTES, 50 * 1024 * 1024)
    storage = LocalFileStorage(tmp_path, validator, chunk_size=64)

    with pytest.raises(FileValidationError):
        await storage.save_video(MemoryUpload("fake.mp4", b"not an mp4"))
    with pytest.raises(FileValidationError):
        await storage.save_telemetry(MemoryUpload("fake.gpx", b"<xml/>"))

    assert not list(tmp_path.rglob("*.part"))
