
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.google_calendar.client import get_google_calendar_service
from src.sync.service import CalendarSyncService

router = APIRouter(prefix="/sync", tags=["Synchronization"])


@router.post("/google-calendar")
async def sync_google_calendar(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    google_service: Annotated[
        Any,
        Depends(get_google_calendar_service),
    ],
):
    sync_service = CalendarSyncService(
        db=db,
        google_service=google_service,
    )

    return await sync_service.sync_calendar(calendar_id="primary")
