import csv
import io
from datetime import UTC, datetime
from uuid import uuid4

from app.application.services.report_generator import ReportGenerator
from app.domain.enums import SeverityLevel


def row(score: float) -> dict:
    return {
        "id": uuid4(),
        "class_code": "pothole",
        "severity_level": SeverityLevel.HIGH,
        "severity_score": score,
        "confidence_score": 0.91,
        "latitude": 41.3,
        "longitude": 19.8,
        "detected_at": datetime.now(UTC),
        "video_id": uuid4(),
        "frame_timestamp_seconds": 1.5,
    }


def test_generates_parseable_csv_and_pdf_entirely_in_memory() -> None:
    rows = [row(0.9), row(0.7)]
    csv_rows = list(csv.DictReader(io.StringIO(ReportGenerator.csv(rows))))
    pdf = ReportGenerator.pdf(rows)

    assert [item["severity_score"] for item in csv_rows] == ["0.9", "0.7"]
    assert b"%PDF" == pdf[:4]
    assert len(pdf) > 500
