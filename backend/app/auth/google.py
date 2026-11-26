"""Google sign-in through Authlib, shared by the app and the account ID helper."""

from typing import Any, cast

import httpx2
from authlib.integrations.starlette_client import OAuth, StarletteOAuth2App
from starlette.requests import Request

from app.config import Settings

METADATA_URL = "https://accounts.google.com/.well-known/openid-configuration"


class IdTokenRejected(Exception):
    pass


def build_google_client(
    settings: Settings, transport: httpx2.AsyncBaseTransport | None = None
) -> StarletteOAuth2App:
    """`transport` lets tests stand in for Google without any network call."""
    if settings.google_client_id is None or settings.google_client_secret is None:
        raise RuntimeError("Google client ID and secret are not set")
    client_kwargs: dict[str, Any] = {
        "scope": "openid",  # no email or profile: only the account ID is needed
        "code_challenge_method": "S256",
        "timeout": 10.0,
    }
    if transport is not None:
        client_kwargs["transport"] = transport
    oauth = OAuth()
    oauth.register(
        name="google",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret.get_secret_value(),
        server_metadata_url=METADATA_URL,
        client_kwargs=client_kwargs,
    )
    return cast(StarletteOAuth2App, oauth.create_client("google"))


async def verified_subject(client: StarletteOAuth2App, request: Request) -> str:
    """Finish the sign-in and return the Google account ID from a validated ID token.

    Authlib checks state, PKCE, the signature, issuer, expiry and nonce.
    """
    token = await client.authorize_access_token(request)
    # Without an ID token, nothing in the response has been validated.
    if "id_token" not in token:
        raise IdTokenRejected("no ID token")
    claims = token["userinfo"]
    # Authlib does not require the audience to be this app, so check it here.
    if claims["aud"] not in (client.client_id, [client.client_id]):
        raise IdTokenRejected("wrong audience")
    subject = claims["sub"]
    if not isinstance(subject, str) or not subject:
        raise IdTokenRejected("no subject")
    return subject
