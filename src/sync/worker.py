
import asyncio
import logging

from src.database import AsyncSessionLocal
from src.google_calendar.client import create_google_calendar_service
from src.sync.service import CalendarSyncService

logger = logging.getLogger(__name__)

POLL_INTERVAL = 30


async def run_sync_worker() -> None:
    logger.info("Google Calendar sync worker started.")

    while True:
        try:
            async with AsyncSessionLocal() as db:
                google_service = await create_google_calendar_service(db)

                sync_service = CalendarSyncService(
                    db=db,
                    google_service=google_service,
                )

                result = await sync_service.sync_calendar(
                    calendar_id="primary"
                )

                logger.info(
                    "Calendar synchronization completed: %s",
                    result,
                )

        except asyncio.CancelledError:
            logger.info("Google Calendar sync worker cancelled.")
            raise

        except Exception:
            logger.exception(
                "Google Calendar background synchronization failed."
            )

        await asyncio.sleep(POLL_INTERVAL)
