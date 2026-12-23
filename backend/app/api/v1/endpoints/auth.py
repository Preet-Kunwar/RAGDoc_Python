from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.auth import LoginRequest, LoginResponse, RegisterUserRequest
from app.schemas.user import UserDto
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
) -> LoginResponse:
    """Authenticate user credentials and return a JWT access token and user profile."""
    auth_service = AuthService(db)
    return auth_service.login(request)


@router.post("/register", response_model=UserDto, status_code=status.HTTP_201_CREATED)
def register(
    request: RegisterUserRequest,
    db: Session = Depends(get_db),
) -> UserDto:
    """Register a new user account with the USER role."""
    auth_service = AuthService(db)
    return auth_service.register_user(request)

