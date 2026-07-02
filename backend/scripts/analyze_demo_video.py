"""Rank video detections by the application's configured severity formula."""

import argparse
import json
from pathlib import Path

from app.domain.services import SeverityCalculator
from app.infrastructure.ai import FrameExtractor, YOLOv8Adapter

DEFAULT_WEIGHTS = {
    "pothole": 0.7,
    "debris": 0.3,
    "pedestrian_at_risk": 0.8,
    "flood": 0.9,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("app/infrastructure/ai/weights/best.pt"),
    )
    parser.add_argument("--sample-fps", type=float, default=2.0)
    parser.add_argument("--confidence", type=float, default=0.05)
    parser.add_argument("--limit", type=int, default=15)
    args = parser.parse_args()

    model = YOLOv8Adapter(args.weights)
    calculator = SeverityCalculator(0.3, 0.6)
    ranked: list[dict[str, object]] = []
    frame_count = 0
    for frame in FrameExtractor(args.sample_fps).extract(args.video):
        frame_count += 1
        for detection in model.detect(frame.image):
            if detection.confidence < args.confidence:
                continue
            assessment = calculator.calculate(
                detection.bounding_box,
                frame.width,
                frame.height,
                DEFAULT_WEIGHTS[detection.class_code],
            )
            ranked.append(
                {
                    "timestamp_seconds": round(frame.timestamp_seconds, 3),
                    "class_code": detection.class_code,
                    "confidence": round(detection.confidence, 6),
                    "severity_score": round(assessment.score, 6),
                    "severity_level": assessment.level.value,
                    "box": {
                        "x": round(detection.bounding_box.x, 2),
                        "y": round(detection.bounding_box.y, 2),
                        "width": round(detection.bounding_box.width, 2),
                        "height": round(detection.bounding_box.height, 2),
                    },
                }
            )
    ranked.sort(key=lambda item: float(item["severity_score"]), reverse=True)
    print(
        json.dumps(
            {
                "video": str(args.video),
                "frames_scanned": frame_count,
                "detections": len(ranked),
                "top": ranked[: args.limit],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
