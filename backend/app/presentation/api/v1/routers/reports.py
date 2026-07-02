from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.report_generator import ReportGenerator
from app.domain.entities.user import User
from app.domain.enums import SeverityLevel, UserRole
from app.infrastructure.database.repositories.hazard_query_repository import (
    HazardQueryRepository,
)
from app.infrastructure.database.session import get_session
from app.presentation.api.v1.dependencies import require_role

router = APIRouter(prefix="/reports", tags=["Reports"])
require_planner_or_admin = require_role({UserRole.PLANNER, UserRole.ADMIN})


@router.get("/export")
async def export_report(
    report_format: Annotated[Literal["csv", "pdf"], Query(alias="format")],
    _user: Annotated[User, Depends(require_planner_or_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
    class_code: Annotated[str | None, Query(alias="class")] = None,
    level: SeverityLevel | None = None,
    date_from: Annotated[datetime | None, Query(alias="from")] = None,
    date_to: Annotated[datetime | None, Query(alias="to")] = None,
    zone_id: UUID | None = None,
) -> StreamingResponse:
    rows = await HazardQueryRepository(session).list_hazards(
        class_code=class_code,
        level=level,
        date_from=date_from,
        date_to=date_to,
        zone_id=zone_id,
    )
    if report_format == "csv":
        content = ReportGenerator.csv(rows).encode("utf-8-sig")
        media_type, filename = "text/csv; charset=utf-8", "hazard-report.csv"
    else:
        content = ReportGenerator.pdf(rows)
        media_type, filename = "application/pdf", "hazard-report.pdf"
    return StreamingResponse(
        iter((content,)),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
