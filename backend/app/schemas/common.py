from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Standard API wrapper matching the Spring Boot ApiResponse<T> DTO."""

    success: bool
    message: str | None = None
    data: T | None = None
    timestamp: datetime = Field(default_factory=datetime.now)


def build_success_response(data: T | None = None, message: str | None = None) -> dict:
    """Create a serialized success ApiResponse dictionary."""
    response = ApiResponse(
        success=True,
        message=message,
        data=data,
        timestamp=datetime.now(),
    )
    return response.model_dump(mode="json")


def build_error_response(message: str, data: object = None) -> dict:
    """Create a serialized error ApiResponse dictionary."""
    response = ApiResponse(
        success=False,
        message=message,
        data=data,
        timestamp=datetime.now(),
    )
    return response.model_dump(mode="json")

