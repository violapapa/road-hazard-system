import asyncio
import os
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.tickets import (
    TicketListResponse,
    TicketResponse,
    TicketStatusUpdate,
)
from app.application.exceptions import FileValidationError
from app.application.use_cases.tickets import TicketService
from app.core.config import Settings, get_settings
from app.domain.entities.ticket import SupportTicket
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.infrastructure.database.repositories.ticket_repository import TicketRepository
from app.infrastructure.database.models import SupportTicketModel, UserModel
from app.infrastructure.database.repositories.administration_repository import (
    AdministrationRepository,
)
from app.infrastructure.database.session import get_session
from app.presentation.api.v1.dependencies import require_admin, require_role

router = APIRouter(prefix="/tickets", tags=["Support tickets"])
require_reporter = require_role({UserRole.OPERATOR, UserRole.PLANNER})
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
ALLOWED_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".txt", ".log"}


def get_ticket_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TicketService:
    return TicketService(TicketRepository(session))


async def response(ticket: SupportTicket, session: AsyncSession) -> TicketResponse:
    reporter = await session.get(UserModel, ticket.reporter_id)
    return TicketResponse(
        id=ticket.id,
        reporter_id=ticket.reporter_id,
        reporter_name=(
            f"{reporter.name} {reporter.surname}"
            if reporter is not None
            else "Deleted user"
        ),
        reporter_role=reporter.role if reporter is not None else UserRole.OPERATOR,
        subject=ticket.subject,
        description=ticket.description,
        status=ticket.status,
        has_attachment=ticket.attachment_path is not None,
        is_archived=ticket.is_archived,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


async def save_attachment(file: UploadFile, settings: Settings) -> str:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise FileValidationError("Attachment must be PDF, PNG, JPG, TXT, or LOG.")
    relative = Path("tickets") / f"{uuid4()}{suffix}"
    target = settings.storage_root.resolve() / relative
    temporary = target.with_suffix(f"{suffix}.part")
    await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
    size = 0
    try:
        with temporary.open("xb") as output:
            while chunk := await file.read(settings.upload_chunk_size_bytes):
                size += len(chunk)
                if size > MAX_ATTACHMENT_BYTES:
                    raise FileValidationError("Attachment must not exceed 5 MiB.")
                await asyncio.to_thread(output.write, chunk)
            if size == 0:
                raise FileValidationError("Attachment is empty.")
            await asyncio.to_thread(output.flush)
            await asyncio.to_thread(os.fsync, output.fileno())
        await asyncio.to_thread(os.replace, temporary, target)
    except Exception:
        await asyncio.to_thread(temporary.unlink, missing_ok=True)
        raise
    return relative.as_posix()


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    subject: Annotated[str, Form(min_length=3, max_length=160)],
    description: Annotated[str, Form(min_length=10, max_length=5000)],
    current_user: Annotated[User, Depends(require_reporter)],
    service: Annotated[TicketService, Depends(get_ticket_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    session: Annotated[AsyncSession, Depends(get_session)],
    attachment: Annotated[UploadFile | None, File()] = None,
) -> TicketResponse:
    attachment_path = (
        await save_attachment(attachment, settings) if attachment else None
    )
    ticket = await service.create(
        current_user.id, subject, description, attachment_path
    )
    await AdministrationRepository(session).audit(
        current_user.id,
        "SUPPORT_TICKET_CREATED",
        "support_ticket",
        ticket.id,
        {"has_attachment": attachment_path is not None},
    )
    await session.commit()
    return await response(ticket, session)


@router.get("", response_model=TicketListResponse)
async def list_tickets(
    _admin: Annotated[User, Depends(require_admin)],
    service: Annotated[TicketService, Depends(get_ticket_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    include_archived: bool = False,
) -> TicketListResponse:
    items = await service.list_all(include_archived)
    return TicketListResponse(
        items=[await response(item, session) for item in items], total=len(items)
    )


@router.patch("/{ticket_id}/status", response_model=TicketResponse)
async def update_ticket_status(
    ticket_id: UUID,
    payload: TicketStatusUpdate,
    _admin: Annotated[User, Depends(require_admin)],
    service: Annotated[TicketService, Depends(get_ticket_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TicketResponse:
    ticket = await service.update_status(ticket_id, payload.status)
    await AdministrationRepository(session).audit(
        _admin.id,
        "TICKET_STATUS_UPDATED",
        "support_ticket",
        ticket_id,
        {"status": payload.status.value},
    )
    await session.commit()
    return await response(ticket, session)


@router.delete("/{ticket_id}", response_model=TicketResponse)
async def archive_ticket(
    ticket_id: UUID,
    _admin: Annotated[User, Depends(require_admin)],
    service: Annotated[TicketService, Depends(get_ticket_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TicketResponse:
    ticket = await service.archive(ticket_id)
    await AdministrationRepository(session).audit(
        _admin.id, "TICKET_ARCHIVED", "support_ticket", ticket_id, {}
    )
    await session.commit()
    return await response(ticket, session)


@router.get("/{ticket_id}/attachment", response_class=FileResponse)
async def download_ticket_attachment(
    ticket_id: UUID,
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileResponse:
    model = await session.get(SupportTicketModel, ticket_id)
    if model is None or model.attachment_path is None:
        raise HTTPException(status_code=404, detail="Ticket attachment not found.")
    root = settings.storage_root.resolve()
    path = (root / model.attachment_path).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Ticket attachment not found.")
    return FileResponse(path, filename=path.name, content_disposition_type="attachment")
