"""Our own signed sign-in sessions. Stateless, so they survive a restart."""

import time
from dataclasses import dataclass

import jwt

from app.core.errors import sign_in_required


@dataclass(frozen=True)
class User:
    id: str
    name: str
    email: str


def issue_session(user: User, secret: str, days: int) -> str:
    claims = {"sub": user.id, "name": user.name, "email": user.email, "exp": int(time.time()) + days * 86400}
    return jwt.encode(claims, secret, algorithm="HS256")


def read_session(token: str, secret: str) -> User:
    try:
        claims = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})
    except jwt.InvalidTokenError:
        raise sign_in_required()
    return User(claims["sub"], claims.get("name", ""), claims.get("email", ""))
