from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from defusedxml import ElementTree

from app.domain.interfaces.ai import ITelemetryReader, ITelemetryReaderFactory
from app.domain.value_objects import GeoPoint


@dataclass(frozen=True, slots=True)
class TimedGeoPoint:
    seconds: float
    point: GeoPoint


class GPXTelemetryReader(ITelemetryReader):
    def __init__(self, path: Path) -> None:
        root = ElementTree.parse(path).getroot()
        raw: list[tuple[datetime, GeoPoint]] = []
        for item in root.findall(".//{*}trkpt"):
            time_text = item.findtext("{*}time")
            if time_text:
                raw.append(
                    (
                        datetime.fromisoformat(time_text.replace("Z", "+00:00")),
                        GeoPoint(float(item.attrib["lat"]), float(item.attrib["lon"])),
                    )
                )
        raw.sort(key=lambda value: value[0])
        if len(raw) < 2:
            raise ValueError("GPX telemetry needs at least two timestamped points.")
        origin = raw[0][0]
        self.points = [
            TimedGeoPoint((time - origin).total_seconds(), point) for time, point in raw
        ]
        self.times = [item.seconds for item in self.points]

    def pair_at(self, seconds: float) -> tuple[GeoPoint, GeoPoint]:
        index = min(max(bisect_right(self.times, seconds), 1), len(self.points) - 1)
        return self.points[index - 1].point, self.points[index].point


class GPXTelemetryReaderFactory(ITelemetryReaderFactory):
    def open(self, path: Path) -> GPXTelemetryReader:
        return GPXTelemetryReader(path)
