from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationException, BadRequestException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.role import Role
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, LoginResponse, RegisterUserRequest
from app.schemas.user import UserDto


class AuthService:
    """Service for user registration and JWT login."""

    def __init__(self, db: Session) -> None:
        self.user_repository = UserRepository(db)

    def register_user(self, request: RegisterUserRequest) -> UserDto:
        """Register a new user with the default USER role."""
        username = request.username.strip()
        email = request.email.strip()

        if not username:
            raise BadRequestException("Username cannot be blank")

        if self.user_repository.exists_by_username(username):
            raise BadRequestException("Username already exists")

        if self.user_repository.exists_by_email(email):
            raise BadRequestException("Email already exists")

        user = User(
            username=username,
            email=email,
            password=hash_password(request.password),
            role=Role.USER,
        )
        saved_user = self.user_repository.save(user)

        return UserDto(
            id=saved_user.id,
            username=saved_user.username,
            email=saved_user.email,
            role=saved_user.role,
        )

    def login(self, request: LoginRequest) -> LoginResponse:
        """Authenticate a user and generate a JWT access token."""
        user = self.user_repository.find_by_username(request.username.strip())
        if user is None:
            raise AuthenticationException("Invalid username or password")

        if not verify_password(request.password, user.password):
            raise AuthenticationException("Invalid username or password")

        token = create_access_token(username=user.username, role=user.role.value)
        user_dto = UserDto(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
        )
        return LoginResponse(accessToken=token, user=user_dto)

