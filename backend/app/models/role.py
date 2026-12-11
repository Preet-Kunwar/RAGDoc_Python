from enum import Enum


class Role(str, Enum):
    """User authorization roles matching the Java Role enum."""

    USER = "USER"
    ADMIN = "ADMIN"

