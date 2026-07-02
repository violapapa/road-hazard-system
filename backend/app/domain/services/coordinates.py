import math

from app.domain.value_objects import BoundingBox, GeoPoint

EARTH_RADIUS_M = 6_371_008.8


class CoordinateTransformer:
    @staticmethod
    def initial_bearing(previous: GeoPoint, current: GeoPoint) -> float:
        lat1, lat2 = map(math.radians, (previous.latitude, current.latitude))
        delta = math.radians(current.longitude - previous.longitude)
        y = math.sin(delta) * math.cos(lat2)
        x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(
            lat2
        ) * math.cos(delta)
        if math.isclose(x, 0, abs_tol=1e-15) and math.isclose(y, 0, abs_tol=1e-15):
            raise ValueError("Distinct GPS readings are required.")
        return (math.degrees(math.atan2(y, x)) + 360) % 360

    @staticmethod
    def destination(
        origin: GeoPoint, distance_m: float, bearing_deg: float
    ) -> GeoPoint:
        angular = distance_m / EARTH_RADIUS_M
        bearing = math.radians(bearing_deg)
        lat, lon = math.radians(origin.latitude), math.radians(origin.longitude)
        out_lat = math.asin(
            math.sin(lat) * math.cos(angular)
            + math.cos(lat) * math.sin(angular) * math.cos(bearing)
        )
        out_lon = lon + math.atan2(
            math.sin(bearing) * math.sin(angular) * math.cos(lat),
            math.cos(angular) - math.sin(lat) * math.sin(out_lat),
        )
        return GeoPoint(
            math.degrees(out_lat), (math.degrees(out_lon) + 540) % 360 - 180
        )

    def transform(
        self,
        *,
        box: BoundingBox,
        image_width: int,
        image_height: int,
        camera_height_m: float,
        camera_tilt_deg: float,
        horizontal_fov_deg: float,
        previous_gps: GeoPoint,
        current_gps: GeoPoint,
    ) -> GeoPoint:
        if (
            image_width <= 0
            or image_height <= 0
            or camera_height_m <= 0
            or not 0 < horizontal_fov_deg < 180
        ):
            raise ValueError("Invalid camera parameters.")
        focal = image_width / (2 * math.tan(math.radians(horizontal_fov_deg) / 2))
        bottom_x, bottom_y = box.x + box.width / 2, box.y + box.height
        angle = math.radians(camera_tilt_deg) + math.atan2(
            bottom_y - image_height / 2, focal
        )
        if not 0 < angle < math.pi / 2:
            raise ValueError("Detection does not intersect the ground plane.")
        forward = camera_height_m / math.tan(angle)
        lateral = (bottom_x - image_width / 2) * forward / focal
        bearing = self.initial_bearing(previous_gps, current_gps) + math.degrees(
            math.atan2(lateral, forward)
        )
        return self.destination(current_gps, math.hypot(forward, lateral), bearing)
