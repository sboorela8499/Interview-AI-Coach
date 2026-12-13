"""Checks the ID token that "Sign in with Google" gives the browser."""

import logging
from functools import lru_cache
from typing import Protocol

import jwt

from app.auth.tokens import User
from app.core.errors import AppError

log = logging.getLogger("app.auth")

_KEYS_URL = "https://www.googleapis.com/oauth2/v3/certs"
_ISSUERS = ["accounts.google.com", "https://accounts.google.com"]


class IdentityVerifier(Protocol):
    def verify(self, credential: str) -> User: ...


@lru_cache
def _google_keys() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(_KEYS_URL)


class GoogleVerifier:
    def __init__(self, client_id: str, keys=None):
        self._client_id = client_id
        self._keys = keys

    def verify(self, credential: str) -> User:
        try:
            keys = self._keys or _google_keys()
            claims = jwt.decode(
                credential,
                keys.get_signing_key_from_jwt(credential).key,
                algorithms=["RS256"],
                audience=self._client_id,  # issued for this app, not someone else's
                issuer=_ISSUERS,
                leeway=30,
                options={"require": ["exp", "aud", "iss", "sub"]},
            )
        except jwt.PyJWKClientConnectionError:
            raise AppError(503, "sign_in_unavailable", "Couldn't reach Google. Try again.")
        except jwt.PyJWTError as e:
            log.warning("Rejected Google credential: %s", type(e).__name__)
            raise AppError(401, "sign_in_failed", "Google sign-in didn't work. Try again.")
        # `sub` never changes for an account; email addresses can.
        return User(f"google:{claims['sub']}", claims.get("name", ""), claims.get("email", ""))
