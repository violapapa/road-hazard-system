import pytest

from app.domain.enums import SeverityLevel
from app.domain.services import CoordinateTransformer, SeverityCalculator
from app.domain.value_objects import BoundingBox, GeoPoint


@pytest.mark.parametrize(
    ("weight", "score", "level"),
    [
        (0.0, 0.0, SeverityLevel.LOW),
        (0.3, 0.3, SeverityLevel.LOW),
        (0.6, 0.6, SeverityLevel.MEDIUM),
        (1.0, 1.0, SeverityLevel.HIGH),
    ],
)
def test_severity_boundaries(weight: float, score: float, level: SeverityLevel) -> None:
    result = SeverityCalculator(0.30, 0.60).calculate(
        BoundingBox(0, 0, 100, 100), 100, 100, weight
    )
    assert result.score == pytest.approx(score)
    assert result.level is level


def test_haversine_destination_moves_known_distance_north() -> None:
    result = CoordinateTransformer.destination(GeoPoint(0, 0), 1000, 0)
    assert result.latitude == pytest.approx(0.0089932, abs=1e-6)
    assert result.longitude == pytest.approx(0, abs=1e-9)


def test_bearing_east_and_centered_ipm_projection() -> None:
    transformer = CoordinateTransformer()
    previous, current = GeoPoint(41.0, 19.0), GeoPoint(41.0, 19.0001)
    assert transformer.initial_bearing(previous, current) == pytest.approx(
        90, abs=0.001
    )
    point = transformer.transform(
        box=BoundingBox(45, 70, 10, 10),
        image_width=100,
        image_height=100,
        camera_height_m=1.5,
        camera_tilt_deg=20,
        horizontal_fov_deg=90,
        previous_gps=previous,
        current_gps=current,
    )
    assert point.longitude > current.longitude
