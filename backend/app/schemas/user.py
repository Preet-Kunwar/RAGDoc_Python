from pydantic import BaseModel, ConfigDict

from app.models.role import Role


class UserDto(BaseModel):
    """Public user representation (never includes password hash)."""

    id: int
    username: str
    email: str
    role: Role

    model_config = ConfigDict(from_attributes=True)


class UpdateUserRoleRequest(BaseModel):
    """Admin request body to change a user's role."""

    role: Role

