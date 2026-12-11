
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool

from src.google_calendar.client import get_google_calendar_service

router = APIRouter(
    prefix="/google-calender",
    tags=["Google Calendar"],
)


@router.get("/events")
async def get_google_events(
    service: Annotated[Any, Depends(get_google_calendar_service)],
):
    now = datetime.now(UTC).isoformat()

    result = await run_in_threadpool(
        lambda: service.events()
        .list(
            calendarId="primary",
            timeMin=now,
            maxResults=10,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    return {
        "calendar_id": "primary",
        "count": len(result.get("items", [])),
        "events": result.get("items", []),
    }
