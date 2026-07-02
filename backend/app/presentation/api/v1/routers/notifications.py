import asyncio
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.notifications import (
    NotificationListResponse,
    NotificationResponse,
)
from app.application.use_cases.notifications import NotificationService
from app.application.exceptions import AuthenticationError
from app.core.config import get_settings
from app.domain.entities.user import User
from app.infrastructure.security import JWTHandler
from app.infrastructure.database.repositories import NotificationRepository
from app.infrastructure.database.repositories.user_repository import UserRepository
from app.infrastructure.database.session import async_session_factory, get_session
from app.presentation.api.v1.dependencies import get_current_user

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.websocket("/ws")
async def notification_stream(websocket: WebSocket) -> None:
    """Push newly persisted notifications to an authenticated browser."""

    await websocket.accept()
    try:
        authentication = await asyncio.wait_for(websocket.receive_json(), timeout=5)
        token = (
            authentication.get("token") if isinstance(authentication, dict) else None
        )
        if not isinstance(token, str):
            raise AuthenticationError("An access token is required.")
        claims = JWTHandler(get_settings()).decode(token, expected_type="access")
        async with async_session_factory() as session:
            user = await UserRepository(session).get_by_id(claims.subject)
            if user is None or not user.is_active:
                raise AuthenticationError("The account is not active.")

        latest_id: UUID | None = None
        while True:
            async with async_session_factory() as session:
                items, _ = await NotificationRepository(session).list_for_user(
                    claims.subject, unread_only=False, offset=0, limit=1
                )
            current = items[0] if items else None
            if current is not None and current.id != latest_id:
                latest_id = current.id
                await websocket.send_json(
                    {
                        "event": "notification",
                        "notification": NotificationResponse.from_entity(
                            current
                        ).model_dump(mode="json"),
                    }
                )
            await asyncio.sleep(1)
    except (AuthenticationError, asyncio.TimeoutError):
        await websocket.close(code=1008)
    except WebSocketDisconnect:
        return


def get_notification_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> NotificationService:
    return NotificationService(NotificationRepository(session))


@router.get("/me", response_model=NotificationListResponse)
async def list_notifications(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NotificationService, Depends(get_notification_service)],
    unread_only: bool = False,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> NotificationListResponse:
    items, total = await service.list_for_user(
        current_user.id, unread_only=unread_only, offset=offset, limit=limit
    )
    return NotificationListResponse(
        items=[NotificationResponse.from_entity(item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> NotificationResponse:
    item = await service.mark_read(notification_id, current_user.id)
    return NotificationResponse.from_entity(item)
