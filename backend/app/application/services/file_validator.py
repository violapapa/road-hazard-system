"""Streaming upload validation rules from FR2.1-FR2.4."""

from pathlib import Path

from app.application.exceptions import FileValidationError


class FileValidator:
    VIDEO_EXTENSION = ".mp4"
    TELEMETRY_EXTENSION = ".gpx"

    def __init__(self, max_video_bytes: int, max_telemetry_bytes: int) -> None:
        self._max_video_bytes = max_video_bytes
        self._max_telemetry_bytes = max_telemetry_bytes

    def validate_video_filename(self, filename: str | None) -> str:
        return self._validate_filename(filename, self.VIDEO_EXTENSION, "video")

    def validate_telemetry_filename(self, filename: str | None) -> str:
        return self._validate_filename(filename, self.TELEMETRY_EXTENSION, "telemetry")

    def validate_video_header(self, header: bytes) -> None:
        if len(header) < 8 or b"ftyp" not in header[4:32]:
            raise FileValidationError("The video is not a valid MP4 file.")

    def validate_telemetry_header(self, header: bytes) -> None:
        if b"<gpx" not in header[:8192].lower():
            raise FileValidationError("The telemetry file is not valid GPX XML.")

    def validate_video_size(self, size_bytes: int) -> None:
        self._validate_size(size_bytes, self._max_video_bytes, "video")

    def validate_telemetry_size(self, size_bytes: int) -> None:
        self._validate_size(size_bytes, self._max_telemetry_bytes, "telemetry")

    @staticmethod
    def _validate_filename(
        filename: str | None, expected_suffix: str, label: str
    ) -> str:
        safe_name = Path(filename or "").name
        if not safe_name or Path(safe_name).suffix.lower() != expected_suffix:
            raise FileValidationError(
                f"The {label} file must use the {expected_suffix} extension."
            )
        return safe_name

    @staticmethod
    def _validate_size(size_bytes: int, maximum: int, label: str) -> None:
        if size_bytes <= 0:
            raise FileValidationError(f"The {label} file is empty.")
        if size_bytes > maximum:
            raise FileValidationError(
                f"The {label} file exceeds the {maximum}-byte limit."
            )
