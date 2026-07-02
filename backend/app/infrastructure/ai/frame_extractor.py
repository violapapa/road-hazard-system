"""Memory-only OpenCV frame sampling with temporal redundancy reduction."""

from pathlib import Path
from typing import Iterator

from app.domain.interfaces.ai import FrameData, IFrameExtractor


class FrameExtractor(IFrameExtractor):
    def __init__(self, sample_fps: float = 2.0) -> None:
        if sample_fps <= 0:
            raise ValueError("Frame sample rate must be positive.")
        self._sample_fps = sample_fps

    def extract(self, video_path: Path) -> Iterator[FrameData]:
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("OpenCV is required by the AI worker.") from exc
        capture = cv2.VideoCapture(str(video_path))
        if not capture.isOpened():
            raise ValueError(f"Video cannot be decoded: {video_path}")
        source_fps = float(capture.get(cv2.CAP_PROP_FPS))
        if source_fps <= 0:
            capture.release()
            raise ValueError("Video reports an invalid frame rate.")
        interval = max(1, round(source_fps / self._sample_fps))
        frame_number = 0
        try:
            while True:
                ok, image = capture.read()
                if not ok:
                    break
                if frame_number % interval == 0:
                    height, width = image.shape[:2]
                    yield FrameData(
                        frame_number=frame_number,
                        timestamp_seconds=frame_number / source_fps,
                        image=image,
                        width=int(width),
                        height=int(height),
                    )
                frame_number += 1
        finally:
            capture.release()
