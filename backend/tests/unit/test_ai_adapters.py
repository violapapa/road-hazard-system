from pathlib import Path

import cv2
import numpy as np
import pytest

from app.infrastructure.ai import FrameExtractor, GPXTelemetryReader


def test_frame_extractor_samples_two_fps_without_saving_frames(tmp_path: Path) -> None:
    video_path = tmp_path / "sample.mp4"
    writer = cv2.VideoWriter(
        str(video_path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (64, 48)
    )
    assert writer.isOpened()
    for index in range(20):
        writer.write(np.full((48, 64, 3), index, dtype=np.uint8))
    writer.release()

    frames = list(FrameExtractor(sample_fps=2).extract(video_path))

    assert [frame.frame_number for frame in frames] == [0, 5, 10, 15]
    assert [frame.timestamp_seconds for frame in frames] == [0.0, 0.5, 1.0, 1.5]
    assert all((frame.width, frame.height) == (64, 48) for frame in frames)


def test_gpx_reader_synchronizes_timestamped_points(tmp_path: Path) -> None:
    path = tmp_path / "route.gpx"
    path.write_text(
        """<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>
        <trkpt lat="41.0" lon="19.0"><time>2026-01-01T00:00:00Z</time></trkpt>
        <trkpt lat="41.0" lon="19.001"><time>2026-01-01T00:00:01Z</time></trkpt>
        <trkpt lat="41.0" lon="19.002"><time>2026-01-01T00:00:02Z</time></trkpt>
        </trkseg></trk></gpx>""",
        encoding="utf-8",
    )

    previous, current = GPXTelemetryReader(path).pair_at(1.5)

    assert previous.longitude == pytest.approx(19.001)
    assert current.longitude == pytest.approx(19.002)
