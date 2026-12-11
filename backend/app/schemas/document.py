from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.document import DocumentStatus


class DocumentMetadataDto(BaseModel):
    """Document metadata DTO matching Java DocumentMetadataDto."""

    id: UUID
    filename: str | None = None
    contentType: str
    fileSize: int | None = None
    totalPages: int | None = None
    totalChunks: int | None = None
    status: DocumentStatus
    errorMessage: str | None = None
    createdAt: datetime
    updatedAt: datetime | None = None
    userId: int | None = None
    ownerUsername: str | None = None
    ownerEmail: str | None = None


class DocumentResponseDto(BaseModel):
    """Upload response DTO matching Java DocumentResponseDto."""

    id: UUID
    fileName: str
    fileSize: int | None = None
    status: DocumentStatus
    chunksCreated: int | None = None
    message: str
    userId: int

