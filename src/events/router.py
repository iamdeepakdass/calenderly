
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from src.events.dependencies import EventServiceDependency
from src.events.exceptions import EventNotFoundError
from src.events.schemas import EventCreate, EventResponse, EventUpdate
from src.google_calendar.exceptions import GoogleCalendarOperationError

router = APIRouter(prefix="/events", tags=["Events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_event(
    data: EventCreate,
    service: EventServiceDependency,
):
    return await service.create_event(data)


@router.get("", response_model=list[EventResponse])
async def get_events(
    service: EventServiceDependency,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    return await service.get_events(skip=skip, limit=limit)


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: UUID,
    service: EventServiceDependency,
):
    try:
        return await service.get_event(event_id)
    except EventNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )


@router.patch("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: UUID,
    data: EventUpdate,
    service: EventServiceDependency,
):
    try:
        return await service.update_event(event_id, data)

    except EventNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    except GoogleCalendarOperationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to update event in Google Calendar",
        )


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_event(
    event_id: UUID,
    service: EventServiceDependency,
):
    try:
        await service.delete_event(event_id)

    except EventNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    except GoogleCalendarOperationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to delete event from Google Calendar",
        )
