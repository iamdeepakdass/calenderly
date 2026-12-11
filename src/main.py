
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from src.config import settings
from src.events.router import router as events_router
from src.google_calendar.calendar_router import router as google_calendar_router
from src.google_calendar.router import router as google_auth_router
from src.sync.router import router as sync_router
from src.sync.worker import run_sync_worker

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    worker_task = asyncio.create_task(run_sync_worker())

    logger.info("Application started.")

    try:
        yield
    finally:
        logger.info("Shutting down application.")

        worker_task.cancel()

        try:
            await worker_task
        except asyncio.CancelledError:
            logger.info("Background worker stopped.")


app = FastAPI(
    title="Google Calendar Synchronization API",
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET,
    same_site="lax",
    https_only=False,  # Local development only
)

app.include_router(events_router)
app.include_router(google_auth_router)
app.include_router(google_calendar_router)
app.include_router(sync_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
