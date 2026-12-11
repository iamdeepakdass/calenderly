
from datetime import UTC
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.database import get_db_session
from src.google_calendar.config import SCOPES
from src.google_calendar.models import GoogleCredentials


async def create_google_calendar_service(db: AsyncSession):
    result = await db.execute(
        select(GoogleCredentials).where(
            GoogleCredentials.id == 1
        )
    )
    stored_credentials = result.scalar_one_or_none()

    if stored_credentials is None:
        raise RuntimeError("Google Calendar is not connected.")

    token_expiry = stored_credentials.token_expiry

    if token_expiry is not None:
        token_expiry = token_expiry.astimezone(
            UTC
        ).replace(tzinfo=None)

    credentials = Credentials(
        token=stored_credentials.access_token,
        refresh_token=stored_credentials.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=stored_credentials.scopes or SCOPES,
        expiry=token_expiry,
    )

    if not credentials.valid:
        if not credentials.refresh_token:
            raise RuntimeError(
                "Google credentials cannot be refreshed."
            )

        try:
            await run_in_threadpool(
                credentials.refresh,
                GoogleAuthRequest(),
            )
        except Exception as exc:
            raise RuntimeError(
                "Google token refresh failed."
            ) from exc

        stored_credentials.access_token = credentials.token
        stored_credentials.token_expiry = credentials.expiry
        await db.commit()

    return await run_in_threadpool(
        lambda: build(
            "calendar",
            "v3",
            credentials=credentials,
            cache_discovery=False,
        )
    )


async def get_google_calendar_service(
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    try:
        return await create_google_calendar_service(db)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc),
        ) from exc
