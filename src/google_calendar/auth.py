
import os

os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"  # Local development only

from google_auth_oauthlib.flow import Flow

from src.config import settings
from src.google_calendar.config import GOOGLE_CLIENT_CONFIG, SCOPES


def create_oauth_flow(
    state: str | None = None,
    code_verifier: str | None = None,
) -> Flow:
    flow = Flow.from_client_config(
        GOOGLE_CLIENT_CONFIG,
        scopes=SCOPES,
        state=state,
    )

    flow.redirect_uri = settings.GOOGLE_REDIRECT_URI

    if code_verifier:
        flow.code_verifier = code_verifier

    return flow


def get_authorization_url() -> tuple[str, str, str]:
    flow = create_oauth_flow()

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )

    return authorization_url, state, flow.code_verifier


def exchange_authorization_code(
    authorization_response: str,
    state: str,
    code_verifier: str,
):
    flow = create_oauth_flow(
        state=state,
        code_verifier=code_verifier,
    )

    flow.fetch_token(
        authorization_response=authorization_response,
    )

    return flow.credentials
