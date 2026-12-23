from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.database.connection import get_db
from app.models.user import User
from app.schemas.common import ApiResponse, build_success_response
from app.schemas.document import DocumentMetadataDto
from app.schemas.user import UpdateUserRoleRequest, UserDto
from app.services.document_service import DocumentService
from app.services.user_service import UserService

router = APIRouter(prefix="/admin", tags=["Admin Management"])


@router.get(
    "/users",
    response_model=ApiResponse[list[UserDto]],
    status_code=status.HTTP_200_OK,
)
def list_all_users(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """List all registered users (ADMIN only)."""
    user_service = UserService(db)
    users = user_service.get_all_users()
    return build_success_response(
        data=[u.model_dump(mode="json") for u in users],
        message="All users fetched successfully",
    )


@router.patch(
    "/users/{user_id}/role",
    response_model=ApiResponse[UserDto],
    status_code=status.HTTP_200_OK,
)
def update_user_role(
    user_id: int,
    request: UpdateUserRoleRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """Update a user's role (ADMIN only)."""
    user_service = UserService(db)
    updated = user_service.update_user_role(user_id, request.role)
    return build_success_response(
        data=updated.model_dump(mode="json"),
        message="User role updated successfully",
    )


@router.get(
    "/documents",
    response_model=ApiResponse[list[DocumentMetadataDto]],
    status_code=status.HTTP_200_OK,
)
def list_all_documents(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """List all documents across all users (ADMIN only)."""
    document_service = DocumentService(db)
    documents = document_service.get_all_documents()
    return build_success_response(
        data=[doc.model_dump(mode="json") for doc in documents],
        message="All documents fetched successfully",
    )


@router.delete(
    "/documents/{document_id}",
    response_model=ApiResponse[None],
    status_code=status.HTTP_200_OK,
)
def delete_any_document_as_admin(
    document_id: UUID,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """Delete any user's document and purge its vector embeddings (ADMIN only)."""
    document_service = DocumentService(db)
    document_service.delete_document(document_id, admin_user)
    return build_success_response(
        data=None,
        message="Document deleted by admin successfully",
    )

