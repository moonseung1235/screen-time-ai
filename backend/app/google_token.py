from __future__ import annotations

import httpx
from jose import jwt


class GoogleTokenError(Exception):
    pass


async def verify_google_id_token(id_token: str, *, expected_audience: str | None) -> dict:
    # Minimal verification:
    # - fetch Google's certs
    # - verify signature + standard claims via jose
    # For MVP we accept single expected audience (android client id).
    async with httpx.AsyncClient(timeout=10) as client:
        certs = (await client.get("https://www.googleapis.com/oauth2/v3/certs")).json()

    try:
        claims = jwt.decode(
            id_token,
            certs,
            algorithms=["RS256"],
            audience=expected_audience,
            options={"verify_aud": expected_audience is not None},
        )
    except Exception as e:  # noqa: BLE001
        raise GoogleTokenError("Invalid Google ID token") from e

    if claims.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise GoogleTokenError("Invalid issuer")
    return claims

