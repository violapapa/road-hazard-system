import csv
import io
from collections.abc import Iterable
from typing import Any

from fpdf import FPDF

REPORT_COLUMNS = (
    "id",
    "class_code",
    "severity_level",
    "severity_score",
    "confidence_score",
    "latitude",
    "longitude",
    "detected_at",
    "video_id",
    "frame_timestamp_seconds",
)


class ReportGenerator:
    @staticmethod
    def csv(rows: Iterable[dict[str, Any]]) -> str:
        output = io.StringIO(newline="")
        writer = csv.DictWriter(
            output, fieldnames=REPORT_COLUMNS, extrasaction="ignore"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {key: getattr(value, "value", value) for key, value in row.items()}
            )
        return output.getvalue()

    @staticmethod
    def pdf(rows: list[dict[str, Any]]) -> bytes:
        pdf = FPDF(orientation="L", unit="mm", format="A4")
        pdf.set_auto_page_break(auto=True, margin=12)
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, "Road Hazard Priority Report", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=8)
        widths = (32, 32, 23, 24, 25, 28, 28, 45)
        headers = (
            "ID",
            "Class",
            "Level",
            "Severity",
            "Confidence",
            "Latitude",
            "Longitude",
            "Detected",
        )
        for header, width in zip(headers, widths, strict=True):
            pdf.cell(width, 7, header, border=1)
        pdf.ln()
        for row in rows:
            values = (
                str(row["id"])[:13],
                str(row["class_code"]),
                str(getattr(row["severity_level"], "value", row["severity_level"])),
                f"{float(row['severity_score']):.3f}",
                f"{float(row['confidence_score']):.3f}",
                "" if row["latitude"] is None else f"{float(row['latitude']):.6f}",
                "" if row["longitude"] is None else f"{float(row['longitude']):.6f}",
                str(row["detected_at"])[:19],
            )
            for value, width in zip(values, widths, strict=True):
                pdf.cell(
                    width,
                    6,
                    value.encode("latin-1", "replace").decode("latin-1"),
                    border=1,
                )
            pdf.ln()
        return bytes(pdf.output())
