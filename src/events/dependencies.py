from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.events.service import EventService
from src.google_calendar.client import get_google_calendar_service


async def get_event_service(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    google_service: Annotated[Any, Depends(get_google_calendar_service)],
) -> EventService:
    return EventService(db, google_service)


EventServiceDependency = Annotated[
    EventService,
    Depends(get_event_service),
]