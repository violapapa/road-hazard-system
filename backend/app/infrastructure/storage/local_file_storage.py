"""Atomic local storage for uploaded videos and telemetry."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

from app.application.exceptions import FileValidationError
from app.application.services.file_validator import FileValidator
from app.domain.interfaces.media import IFileStorage, IUploadStream
from app.domain.value_objects.storage import StoredFile


class LocalFileStorage(IFileStorage):
    def __init__(
        self,
        root: Path,
        validator: FileValidator,
        chunk_size: int,
    ) -> None:
        self._root = root.resolve()
        self._validator = validator
        self._chunk_size = chunk_size

    async def save_video(self, source: IUploadStream) -> StoredFile:
        self._validator.validate_video_filename(source.filename)
        return await self._save(source, "videos", ".mp4", is_video=True)

    async def save_telemetry(self, source: IUploadStream) -> StoredFile:
        self._validator.validate_telemetry_filename(source.filename)
        return await self._save(source, "telemetry", ".gpx", is_video=False)

    async def delete(self, path: str) -> None:
        target = (self._root / path).resolve()
        if self._root not in target.parents:
            raise ValueError("Refusing to delete a file outside the storage root.")
        await asyncio.to_thread(target.unlink, missing_ok=True)

    async def _save(
        self,
        source: IUploadStream,
        directory: str,
        suffix: str,
        *,
        is_video: bool,
    ) -> StoredFile:
        relative_path = Path(directory) / f"{uuid4()}{suffix}"
        target = self._root / relative_path
        temporary = target.with_suffix(f"{target.suffix}.part")
        await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
        size = 0
        first_chunk = True
        try:
            with temporary.open("xb") as output:
                while chunk := await source.read(self._chunk_size):
                    if first_chunk:
                        if is_video:
                            self._validator.validate_video_header(chunk)
                        else:
                            self._validator.validate_telemetry_header(chunk)
                        first_chunk = False
                    size += len(chunk)
                    if is_video:
                        self._validator.validate_video_size(size)
                    else:
                        self._validator.validate_telemetry_size(size)
                    await asyncio.to_thread(output.write, chunk)
                await asyncio.to_thread(output.flush)
                await asyncio.to_thread(os.fsync, output.fileno())
            if first_chunk:
                raise FileValidationError("The uploaded file is empty.")
            await asyncio.to_thread(os.replace, temporary, target)
        except Exception:
            await asyncio.to_thread(temporary.unlink, missing_ok=True)
            raise
        return StoredFile(path=relative_path.as_posix(), size_bytes=size)
