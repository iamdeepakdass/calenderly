
import logging
from typing import Any
from datetime import UTC, datetime
from uuid import UUID

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.events.exceptions import EventNotFoundError
from src.events.models import Event
from src.events.schemas import EventCreate, EventUpdate
from src.google_calendar.exceptions import GoogleCalendarOperationError
from src.google_calendar.mapper import event_to_google_resource, event_update_to_google_resource


logger = logging.getLogger(__name__)

class EventService:
    def __init__(self, db: AsyncSession, google_service: Any):
        self.db = db
        self.google_service = google_service

    async def create_event(self, data: EventCreate) -> Event:
        resource = event_to_google_resource(data)

        # First create the event in Google Calendar.
        try:
            google_event = await run_in_threadpool(
                lambda: self.google_service.events()
                .insert(calendarId="primary", body=resource)
                .execute()
            )
            
        except Exception as exc:
            logger.exception("Failed to create Google Calendar event")
            raise GoogleCalendarOperationError() from exc

        google_event_id = google_event.get("id")

        if not google_event_id:
            raise GoogleCalendarOperationError(
                "Google Calendar did not return an event ID."
            )

        # Then persist the event and its Google ID in PostgreSQL.
        event = Event(
            **data.model_dump(),
            calendar_id="primary",
            google_event_id=google_event_id,
            google_etag=google_event.get("etag"),
        )

        try:
            self.db.add(event)
            await self.db.commit()
            await self.db.refresh(event)
            return event

        except Exception:
            await self.db.rollback()

            # Compensation: remove the Google event if DB persistence fails.
            try:
                await run_in_threadpool(
                    lambda: self.google_service.events()
                    .delete(
                        calendarId="primary",
                        eventId=google_event_id,
                    )
                    .execute()
                )
            except Exception:
                logger.exception(
                    "Failed to clean up Google event %s after DB failure",
                    google_event_id,
                )

            raise

    async def get_event(self, event_id: UUID) -> Event:
        query = select(Event).where(
            Event.id == event_id,
            Event.deleted_at.is_(None),
        )

        result = await self.db.execute(query)
        event = result.scalar_one_or_none()

        if event is None:
            raise EventNotFoundError()

        return event

    async def get_events(
        self,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Event]:
        query = (
            select(Event)
            .where(Event.deleted_at.is_(None))
            .order_by(Event.start_at)
            .offset(skip)
            .limit(limit)
        )

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_event(
        self,
        event_id: UUID,
        data: EventUpdate,
    ) -> Event:
        event = await self.get_event(event_id)

        if not event.google_event_id:
            raise GoogleCalendarOperationError(
                "This event is not linked to Google Calendar."
            )

        updates = data.model_dump(exclude_unset=True)

        new_start = updates.get("start_at", event.start_at)
        new_end = updates.get("end_at", event.end_at)

        if new_end <= new_start:
            raise ValueError("end_at must be later than start_at")

        resource = event_update_to_google_resource(
            data,
            existing_timezone=event.timezone,
        )

        # Update Google Calendar first.
        try:
            google_event = await run_in_threadpool(
                lambda: self.google_service.events()
                .patch(
                    calendarId=event.calendar_id,
                    eventId=event.google_event_id,
                    body=resource,
                )
                .execute()
            )
        except Exception as exc:
            logger.exception("Failed to update Google Calendar event")
            raise GoogleCalendarOperationError() from exc

        # Update PostgreSQL after Google succeeds.
        try:
            for field, value in updates.items():
                setattr(event, field, value)

            event.google_etag = google_event.get("etag", event.google_etag)

            await self.db.commit()
            await self.db.refresh(event)

            return event

        except Exception:
            await self.db.rollback()
            logger.exception(
                "Google event was updated, but PostgreSQL persistence failed."
            )
            raise

    async def delete_event(self, event_id: UUID) -> None:
        event = await self.get_event(event_id)

        if not event.google_event_id:
            raise GoogleCalendarOperationError(
                "This event is not linked to Google Calendar."
            )

        # Delete from Google Calendar first.
        try:
            await run_in_threadpool(
                lambda: self.google_service.events()
                .delete(
                    calendarId=event.calendar_id,
                    eventId=event.google_event_id,
                )
                .execute()
            )
        except Exception as exc:
            logger.exception("Failed to delete Google Calendar event")
            raise GoogleCalendarOperationError() from exc

        # Soft-delete in PostgreSQL.
        try:
            event.deleted_at = datetime.now(UTC)
            await self.db.commit()

        except Exception:
            await self.db.rollback()
            logger.exception(
                "Google event was deleted, but PostgreSQL update failed."
            )
            raise
