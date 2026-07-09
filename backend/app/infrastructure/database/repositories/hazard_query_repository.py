import json
from datetime import datetime
from uuid import UUID

from geoalchemy2 import Geometry
from geoalchemy2.elements import WKTElement
from sqlalchemy import case, cast, func, select, true, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import SeverityLevel
from app.infrastructure.database.models import (
    HazardClassModel,
    HazardModel,
    ProcessingTaskModel,
    VideoFrameModel,
    VideoUploadModel,
    ZoneModel,
)


class HazardQueryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _base_query(preferred_zone_id: UUID | None = None):
        point = cast(HazardModel.location_point, Geometry("POINT", srid=4326))
        zone_boundary = cast(ZoneModel.polygon_boundary, Geometry("POLYGON", srid=4326))
        zone_order = []
        if preferred_zone_id is not None:
            zone_order.append(case((ZoneModel.id == preferred_zone_id, 0), else_=1))
        zone_order.extend((ZoneModel.created_at, ZoneModel.id))
        containing_zone = (
            select(ZoneModel.id, ZoneModel.name)
            .where(func.ST_Within(point, zone_boundary))
            .order_by(*zone_order)
            .limit(1)
            .correlate(HazardModel)
            .lateral()
        )
        return (
            select(
                HazardModel.id,
                VideoUploadModel.id.label("video_id"),
                VideoFrameModel.frame_timestamp_seconds,
                HazardClassModel.code.label("class_code"),
                HazardClassModel.label_sq.label("class_label"),
                HazardModel.confidence_score,
                HazardModel.bbox_x,
                HazardModel.bbox_y,
                HazardModel.bbox_width,
                HazardModel.bbox_height,
                HazardModel.severity_score,
                HazardModel.severity_level,
                func.ST_Y(point).label("latitude"),
                func.ST_X(point).label("longitude"),
                containing_zone.c.id.label("zone_id"),
                containing_zone.c.name.label("zone_name"),
                HazardModel.detected_at,
                HazardModel.resolved_at,
                HazardModel.resolved_by_user_id,
            )
            .join(VideoFrameModel, VideoFrameModel.id == HazardModel.frame_id)
            .join(
                ProcessingTaskModel,
                ProcessingTaskModel.id == HazardModel.processing_task_id,
            )
            .join(
                VideoUploadModel,
                VideoUploadModel.id == ProcessingTaskModel.video_upload_id,
            )
            .join(HazardClassModel, HazardClassModel.id == HazardModel.hazard_class_id)
            .outerjoin(containing_zone, true())
        )

    async def list_hazards(
        self,
        *,
        class_code: str | None = None,
        level: SeverityLevel | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        zone_id: UUID | None = None,
    ) -> list[dict]:
        query = self._base_query(zone_id).where(HazardModel.resolved_at.is_(None))
        if class_code:
            query = query.where(HazardClassModel.code == class_code)
        if level:
            query = query.where(HazardModel.severity_level == level)
        if date_from:
            query = query.where(HazardModel.detected_at >= date_from)
        if date_to:
            query = query.where(HazardModel.detected_at <= date_to)
        if zone_id:
            zone_boundary = (
                select(cast(ZoneModel.polygon_boundary, Geometry("POLYGON", srid=4326)))
                .where(ZoneModel.id == zone_id)
                .scalar_subquery()
            )
            hazard_point = cast(
                HazardModel.location_point, Geometry("POINT", srid=4326)
            )
            query = query.where(func.ST_Within(hazard_point, zone_boundary))
        query = query.order_by(
            HazardModel.severity_score.desc(), HazardModel.detected_at.desc()
        )
        return [dict(row._mapping) for row in (await self.session.execute(query)).all()]

    async def list_video_hazards(self, video_id: UUID) -> list[dict]:
        query = (
            self._base_query()
            .where(VideoUploadModel.id == video_id)
            .where(HazardModel.resolved_at.is_(None))
            .order_by(VideoFrameModel.frame_timestamp_seconds)
        )
        return [dict(row._mapping) for row in (await self.session.execute(query)).all()]

    async def resolve_hazard(self, hazard_id: UUID, resolver_id: UUID) -> bool:
        result = await self.session.execute(
            update(HazardModel)
            .where(HazardModel.id == hazard_id, HazardModel.resolved_at.is_(None))
            .values(resolved_at=func.now(), resolved_by_user_id=resolver_id)
        )
        await self.session.commit()
        return bool(result.rowcount)

    async def create_zone(
        self, creator_id: UUID, name: str, coordinates: list[list[list[float]]]
    ) -> dict:
        ring = coordinates[0]
        polygon = (
            "POLYGON(("
            + ",".join(f"{position[0]} {position[1]}" for position in ring)
            + "))"
        )
        model = ZoneModel(
            name=name,
            created_by_user_id=creator_id,
            polygon_boundary=WKTElement(polygon, srid=4326),
        )
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        await self.session.commit()
        return {
            "id": model.id,
            "name": model.name,
            "created_by_user_id": model.created_by_user_id,
            "coordinates": coordinates,
            "created_at": model.created_at,
        }

    async def list_zones(self) -> list[dict]:
        geometry = cast(ZoneModel.polygon_boundary, Geometry("POLYGON", srid=4326))
        rows = (
            await self.session.execute(
                select(ZoneModel, func.ST_AsGeoJSON(geometry)).order_by(
                    ZoneModel.created_at.desc()
                )
            )
        ).all()
        return [
            {
                "id": model.id,
                "name": model.name,
                "created_by_user_id": model.created_by_user_id,
                "coordinates": json.loads(geojson)["coordinates"],
                "created_at": model.created_at,
            }
            for model, geojson in rows
        ]

    async def delete_zone(
        self, zone_id: UUID, actor_id: UUID, *, allow_any: bool = False
    ) -> str:
        model = await self.session.get(ZoneModel, zone_id)
        if model is None:
            return "not_found"
        if not allow_any and model.created_by_user_id != actor_id:
            return "forbidden"
        await self.session.delete(model)
        await self.session.commit()
        return "deleted"

    async def rename_zone(
        self, zone_id: UUID, actor_id: UUID, name: str, *, allow_any: bool = False
    ) -> tuple[str, dict | None]:
        model = await self.session.get(ZoneModel, zone_id)
        if model is None:
            return "not_found", None
        if not allow_any and model.created_by_user_id != actor_id:
            return "forbidden", None
        model.name = name.strip()
        geometry = cast(ZoneModel.polygon_boundary, Geometry("POLYGON", srid=4326))
        geojson = await self.session.scalar(
            select(func.ST_AsGeoJSON(geometry)).where(ZoneModel.id == model.id)
        )
        await self.session.commit()
        return "updated", {
            "id": model.id,
            "name": model.name,
            "created_by_user_id": model.created_by_user_id,
            "coordinates": json.loads(geojson)["coordinates"],
            "created_at": model.created_at,
        }
