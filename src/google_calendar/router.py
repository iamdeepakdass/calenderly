
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import JSONResponse, RedirectResponse

from src.database import get_db_session
from src.google_calendar.auth import exchange_authorization_code, get_authorization_url
from src.google_calendar.models import GoogleCredentials

router = APIRouter(prefix="/auth", tags=["Google Authentication"])

logger = logging.getLogger(__name__)

@router.get("/google")
async def google_login(request: Request):
    authorization_url, state, code_verifier = get_authorization_url()

    request.session["oauth_state"] = state
    request.session["oauth_code_verifier"] = code_verifier

    return RedirectResponse(authorization_url)


@router.get("/google/callback")
async def google_callback(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    if request.query_params.get("error"):
        raise HTTPException(
            status_code=400,
            detail="Google authorization was denied",
        )

    expected_state = request.session.get("oauth_state")
    code_verifier = request.session.get("oauth_code_verifier")

    if not expected_state or not code_verifier:
        raise HTTPException(
            status_code=400,
            detail="OAuth session expired. Please authorize again.",
    )

    try:
        credentials = await run_in_threadpool(
            exchange_authorization_code,
            str(request.url),
            expected_state,
            code_verifier,
        )
    except Exception as exc:
        logger.exception("Google OAuth token exchange failed")
        print("OAuth error details:", repr(exc))
        raise HTTPException(
            status_code=400,
            detail=f"Google authorization failed: {type(exc).__name__}",
        ) from exc
    request.session.pop("oauth_state", None)
    request.session.pop("oauth_code_verifier", None)
    # Retrieve the existing credentials, if any.
    result = await db.execute(
        select(GoogleCredentials).where(GoogleCredentials.id == 1)
    )
    stored_credentials = result.scalar_one_or_none()

    refresh_token = credentials.refresh_token

    # Google might not return a new refresh token on reauthorization.
    if not refresh_token and stored_credentials:
        refresh_token = stored_credentials.refresh_token

    if not refresh_token:
        raise HTTPException(
            status_code=400,
            detail="No refresh token received from Google. Please authorize again.",
        )

    if stored_credentials:
        stored_credentials.access_token = credentials.token
        stored_credentials.refresh_token = refresh_token
        stored_credentials.token_expiry = credentials.expiry
        stored_credentials.scopes = credentials.scopes
    else:
        stored_credentials = GoogleCredentials(
            id=1,
            access_token=credentials.token,
            refresh_token=refresh_token,
            token_expiry=credentials.expiry,
            scopes=credentials.scopes,
        )
        db.add(stored_credentials)

    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    request.session.pop("oauth_state", None)

    return JSONResponse(
        {"message": "Google Calendar connected successfully"}
    )
