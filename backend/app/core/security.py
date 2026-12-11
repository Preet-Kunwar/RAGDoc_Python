from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher

from app.core.config import settings
from app.core.exceptions import AuthenticationException

# Support Argon2 for new passwords and Bcrypt for existing Spring Boot password hashes.
password_hasher = PasswordHash((Argon2Hasher(), BcryptHasher()))


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using Argon2."""
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a stored Argon2 or Bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    try:
        return password_hasher.verify(plain_password, hashed_password)
    except Exception:
        return False


def create_access_token(username: str, role: str) -> str:
    """Create a signed JWT access token matching the Java JwtService claims."""
    now = datetime.now(timezone.utc)
    expiration_seconds = settings.jwt_expiration / 1000.0
    expire_at = now + timedelta(seconds=expiration_seconds)

    payload: dict[str, Any] = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": expire_at,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token


def decode_access_token(token: str) -> dict[str, Any]:
    """Validate and decode a JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationException("Token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationException("Invalid authentication token") from exc


def extract_username(token: str) -> str:
    """Extract the 'sub' (username) claim from a valid JWT token."""
    payload = decode_access_token(token)
    username = payload.get("sub")
    if not username or not isinstance(username, str):
        raise AuthenticationException("Token is missing subject claim")
    return username

