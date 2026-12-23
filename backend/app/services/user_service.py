from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundException
from app.models.role import Role
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserDto


class UserService:
    """Service for user lookup and admin user management."""

    def __init__(self, db: Session) -> None:
        self.user_repository = UserRepository(db)

    def to_dto(self, user: User) -> UserDto:
        """Convert a User ORM entity into a safe UserDto without password."""
        return UserDto(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
        )

    def get_all_users(self) -> list[UserDto]:
        """Return all users for admin management."""
        users = self.user_repository.find_all()
        result: list[UserDto] = []
        for user in users:
            result.append(self.to_dto(user))
        return result

    def update_user_role(self, user_id: int, new_role: Role) -> UserDto:
        """Update a user's role (ADMIN operation)."""
        user = self.user_repository.find_by_id(user_id)
        if user is None:
            raise ResourceNotFoundException(f"User not found with id: {user_id}")

        updated = self.user_repository.update_role(user, new_role)
        return self.to_dto(updated)

