from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationException, AuthorizationException
from app.core.security import extract_username
from app.database.connection import get_db
from app.models.role import Role
from app.models.user import User
from app.repositories.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate the request using the Bearer JWT token and return the User."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationException("Unauthorized")

    token = credentials.credentials
    username = extract_username(token)

    user_repo = UserRepository(db)
    user = user_repo.find_by_username(username)
    if user is None:
        raise AuthenticationException("User not found")

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user has the ADMIN role."""
    if current_user.role != Role.ADMIN:
        raise AuthorizationException("Access denied: ADMIN role required")
    return current_user

