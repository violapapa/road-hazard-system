from app.domain.enums import SeverityLevel
from app.domain.value_objects import BoundingBox, SeverityAssessment


class SeverityCalculator:
    def __init__(self, low_max: float, medium_max: float) -> None:
        if not 0 <= low_max < medium_max <= 1:
            raise ValueError("Severity thresholds must satisfy 0 <= low < medium <= 1.")
        self.low_max = low_max
        self.medium_max = medium_max

    def calculate(
        self, box: BoundingBox, image_width: int, image_height: int, weight: float
    ) -> SeverityAssessment:
        if image_width <= 0 or image_height <= 0 or box.width < 0 or box.height < 0:
            raise ValueError("Image and bounding-box dimensions are invalid.")
        if not 0 <= weight <= 1:
            raise ValueError("Class weight must be in [0,1].")
        score = (
            min(1.0, (box.width * box.height) / (image_width * image_height)) * weight
        )
        level = (
            SeverityLevel.LOW
            if score <= self.low_max
            else SeverityLevel.MEDIUM
            if score <= self.medium_max
            else SeverityLevel.HIGH
        )
        return SeverityAssessment(score, level)
