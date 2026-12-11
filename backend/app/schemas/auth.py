from pydantic import BaseModel, field_validator

from app.schemas.user import UserDto


class LoginRequest(BaseModel):
    """Login request payload matching Java LoginRequest."""

    username: str
    password: str


class RegisterUserRequest(BaseModel):
    """User registration payload matching Java RegisterUserRequest."""

    username: str
    email: str
    password: str

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Username cannot be blank")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Please provide a valid email address")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value or len(value) < 6:
            raise ValueError("Password must be at least 6 characters long")
        return value


class LoginResponse(BaseModel):
    """Login response payload matching Java LoginResponse."""

    accessToken: str
    user: UserDto

