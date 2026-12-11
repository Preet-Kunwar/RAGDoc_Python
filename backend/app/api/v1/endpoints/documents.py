from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.database.connection import get_db
from app.models.user import User
from app.schemas.common import ApiResponse, build_success_response
from app.schemas.document import DocumentMetadataDto, DocumentResponseDto
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Document Management"])


@router.post(
    "/upload",
    response_model=ApiResponse[DocumentResponseDto],
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Upload and index a single document (PDF, DOCX, TXT, MD, CSV)."""
    document_service = DocumentService(db)
    result = await document_service.upload_and_process(file, current_user)
    return build_success_response(
        data=result.model_dump(mode="json"),
        message="Documents uploaded and indexed successfully",
    )


@router.post(
    "/upload-multiple",
    response_model=ApiResponse[list[DocumentResponseDto]],
    status_code=status.HTTP_201_CREATED,
)
async def upload_multiple_documents(
    files: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Upload and index multiple documents simultaneously."""
    document_service = DocumentService(db)
    results = await document_service.upload_multiple_documents(files, current_user)
    return build_success_response(
        data=[item.model_dump(mode="json") for item in results],
        message="Document uploaded successfully",
    )


@router.get(
    "/user",
    response_model=ApiResponse[list[DocumentMetadataDto]],
    status_code=status.HTTP_200_OK,
)
def get_user_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """List all uploaded documents belonging to the logged-in user."""
    document_service = DocumentService(db)
    documents = document_service.get_documents_by_user(current_user)
    return build_success_response(
        data=[doc.model_dump(mode="json") for doc in documents],
        message="All documents is here",
    )


@router.get(
    "",
    response_model=ApiResponse[list[DocumentMetadataDto]],
    status_code=status.HTTP_200_OK,
)
def get_all_documents_admin(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """List all uploaded documents across all users (ADMIN only)."""
    document_service = DocumentService(db)
    documents = document_service.get_all_documents()
    return build_success_response(
        data=[doc.model_dump(mode="json") for doc in documents],
        message="All documents is here",
    )


@router.get(
    "/{document_id}",
    response_model=ApiResponse[DocumentMetadataDto],
    status_code=status.HTTP_200_OK,
)
def get_document_by_id(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Get metadata of a specific document by ID."""
    document_service = DocumentService(db)
    document = document_service.get_document_by_id(document_id, current_user)
    return build_success_response(
        data=document.model_dump(mode="json"),
        message="Single document is here",
    )


@router.delete(
    "/{document_id}",
    response_model=ApiResponse[None],
    status_code=status.HTTP_200_OK,
)
def delete_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Delete a document and purge its vector embeddings from PGVector."""
    document_service = DocumentService(db)
    document_service.delete_document(document_id, current_user)
    return build_success_response(
        data=None,
        message="Document deleted successfully",
    )

