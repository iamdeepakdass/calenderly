import logging
from datetime import UTC, datetime
from typing import Any

from fastapi.concurrency import run_in_threadpool
from googleapiclient.errors import HttpError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.events.models import Event
from src.sync.mapper import google_event_to_model
from src.sync.models import SyncState

logger = logging.getLogger(__name__)

class CalendarSyncService:
    def __init__(
        self,
        db: AsyncSession,
        google_service: Any,
    ):
        self.db = db
        self.google_service = google_service

    async def fetch_google_changes(
        self,
        calendar_id: str,
        sync_token: str | None = None,
    ) -> tuple[list[dict], str]:
        """
        Fetch all pages of Google Calendar changes.

        Returns:
            A list of changed events and the next sync token.
        """

        events = []
        page_token = None
        next_sync_token = None

        while True:
            params = {
                "calendarId": calendar_id,
                "maxResults": 2500,
                "showDeleted": True,
            }

            if sync_token:
                params["syncToken"] = sync_token

            if page_token:
                params["pageToken"] = page_token

            response = await run_in_threadpool(
                lambda params=params: (
                    self.google_service.events()
                    .list(**params)
                    .execute()
                )
            )

            events.extend(response.get("items", []))

            page_token = response.get("nextPageToken")

            if not page_token:
                next_sync_token = response.get("nextSyncToken")
                break

        if not next_sync_token:
            raise RuntimeError(
                "Google Calendar did not return a nextSyncToken."
            )

        return events, next_sync_token

    async def upsert_google_event(
        self,
        google_event: dict,
        calendar_id: str,
    ) -> None:
        """
        Insert a new Google event or update an existing one.
        """

        google_event_id = google_event.get("id")

        if not google_event_id:
            return

        result = await self.db.execute(
            select(Event).where(
                Event.calendar_id == calendar_id,
                Event.google_event_id == google_event_id,
            )
        )

        existing_event = result.scalar_one_or_none()

        if google_event.get("status") == "cancelled":
            if existing_event:
                existing_event.deleted_at = datetime.now(UTC)
            return

        # Recurring instance exceptions are not represented as
        # independent database records in our initial design.
        if google_event.get("recurringEventId"):
            return

        event_data = google_event_to_model(
            google_event,
            calendar_id,
        )

        if existing_event:
            for field, value in event_data.items():
                setattr(existing_event, field, value)

            # Restore the event if it was previously soft-deleted.
            existing_event.deleted_at = None
        else:
            new_event = Event(**event_data)
            self.db.add(new_event)

    async def sync_calendar(
        self,
        calendar_id: str = "primary",
    ) -> dict:
        """
        Synchronize Google Calendar changes into PostgreSQL.
        """

        result = await self.db.execute(
            select(SyncState).where(
                SyncState.calendar_id == calendar_id
            )
        )

        sync_state = result.scalar_one_or_none()

        if sync_state is None:
            sync_state = SyncState(
                calendar_id=calendar_id,
                sync_status="running",
            )
            self.db.add(sync_state)
            await self.db.flush()
        else:
            sync_state.sync_status = "running"
            sync_state.last_error = None

        try:
            try:
                events, next_sync_token = (
                    await self.fetch_google_changes(
                        calendar_id,
                        sync_state.sync_token,
                    )
                )

            except HttpError as exc:
                if exc.resp.status != 410:
                    raise

                # The previous sync token has expired.
                sync_state.sync_token = None
                await self.db.commit()

                # Perform a fresh full synchronization.
                events, next_sync_token = (
                    await self.fetch_google_changes(calendar_id)
                )
            logger.info(
                "Google returned %d changed events for calendar %s",
                len(events),
                calendar_id,
            )   
            for google_event in events:
                logger.info(
                    "Processing Google event: id=%s, status=%s, updated=%s, recurringEventId=%s",
                    google_event.get("id"),
                    google_event.get("status"),
                    google_event.get("updated"),
                    google_event.get("recurringEventId"),
                )
                await self.upsert_google_event(
                    google_event,
                    calendar_id,
                )

            sync_state.sync_token = next_sync_token
            sync_state.last_synced_at = datetime.now(UTC)
            sync_state.sync_status = "success"
            sync_state.last_error = None

            await self.db.commit()

            return {
                "calendar_id": calendar_id,
                "processed_events": len(events),
                "sync_status": "success",
            }

        except Exception as exc:
            await self.db.rollback()

            # Record the failure without retaining partial event changes.
            result = await self.db.execute(
                select(SyncState).where(
                    SyncState.calendar_id == calendar_id
                )
            )
            sync_state = result.scalar_one_or_none()

            if sync_state is None:
                sync_state = SyncState(
                    calendar_id=calendar_id,
                    sync_status="failed",
                    last_error=str(exc)[:2000],
                )
                self.db.add(sync_state)
            else:
                sync_state.sync_status = "failed"
                sync_state.last_error = str(exc)[:2000]

            await self.db.commit()
            raise

