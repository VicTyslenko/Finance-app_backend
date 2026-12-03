"""Tokens: created at login/signup, verified on every protected route."""

import os
from datetime import UTC, datetime, timedelta

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is not set - check your .env")

JWT_ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(days=7)

password_hash = PasswordHash.recommended()  # Argon2, shared by signup and login
bearer = HTTPBearer()  # reads "Authorization: Bearer <token>"


def create_access_token(user_id: int) -> str:
    """Signed token that says 'this is user N' until it expires."""
    payload = {"sub": str(user_id), "exp": datetime.now(UTC) + TOKEN_LIFETIME}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
) -> int:
    """Dependency: the user_id from a valid token, or 401."""
    try:
        payload = jwt.decode(
            credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM]
        )
    except jwt.InvalidTokenError:  # bad signature, malformed, or expired
        raise HTTPException(401, "Invalid or expired token")
    return int(payload["sub"])
