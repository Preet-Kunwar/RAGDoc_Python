from datetime import datetime
import logging
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationException, DocumentProcessingException, ResourceNotFoundException
from app.models.document import DocumentMetadata, DocumentStatus
from app.models.role import Role
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import DocumentMetadataDto, DocumentResponseDto
from app.services.embedding_service import EmbeddingService, embedding_service
from app.utils.document_parser import parse_document_bytes
from app.utils.text_chunker import chunk_parsed_pages

logger = logging.getLogger(__name__)


class DocumentService:
    """Service for document upload, parsing, chunking, indexing, and management."""

    def __init__(
        self,
        db: Session,
        embedder: EmbeddingService | None = None,
    ) -> None:
        self.db = db
        self.document_repository = DocumentRepository(db)
        self.embedding_service = embedder if embedder is not None else embedding_service

    async def upload_and_process(self, file: UploadFile, user: User) -> DocumentResponseDto:
        """Upload a single document, parse it, chunk it, and store embeddings."""
        filename = file.filename if file.filename else "document"
        content_type = file.content_type if file.content_type else "application/octet-stream"
        file_bytes = await file.read()

        now = datetime.now()
        doc_metadata = DocumentMetadata(
            filename=filename,
            content_type=content_type,
            file_size=len(file_bytes),
            status=DocumentStatus.UPLOADING,
            created_at=now,
            updated_at=now,
            user_id=user.id,
        )
        doc_metadata = self.document_repository.save(doc_metadata)

        try:
            doc_metadata.status = DocumentStatus.PROCESSING
            doc_metadata.updated_at = datetime.now()
            self.document_repository.save(doc_metadata)

            parsed_pages = parse_document_bytes(filename, content_type, file_bytes)
            if not parsed_pages:
                raise DocumentProcessingException(
                    "Document appears to be empty or unscannable"
                )

            doc_metadata.total_pages = len(parsed_pages)
            chunks = chunk_parsed_pages(parsed_pages)
            if not chunks:
                raise DocumentProcessingException(
                    "Document appears to be empty or unscannable"
                )

            chunk_texts: list[str] = []
            chunk_metadatas: list[dict] = []

            for chunk in chunks:
                chunk_texts.append(chunk.text)
                meta: dict = {
                    "documentId": str(doc_metadata.id),
                    "fileName": doc_metadata.filename,
                    "contentType": doc_metadata.content_type,
                    "chunkIndex": chunk.chunk_index,
                    "userId": str(user.id),
                }
                if chunk.page_number is not None:
                    meta["pageNumber"] = chunk.page_number
                chunk_metadatas.append(meta)

            embeddings = self.embedding_service.generate_embeddings(chunk_texts)
            self.embedding_service.store_chunks(
                db=self.db,
                texts=chunk_texts,
                metadatas=chunk_metadatas,
                embeddings=embeddings,
            )

            doc_metadata.status = DocumentStatus.INDEXED
            doc_metadata.total_chunks = len(chunks)
            doc_metadata.error_message = None
            doc_metadata.updated_at = datetime.now()
            doc_metadata = self.document_repository.save(doc_metadata)

            logger.info(
                "Successfully indexed document [id=%s, name=%s, chunks=%s]",
                doc_metadata.id,
                doc_metadata.filename,
                len(chunks),
            )

            return DocumentResponseDto(
                id=doc_metadata.id,
                fileName=doc_metadata.filename or filename,
                fileSize=doc_metadata.file_size,
                status=doc_metadata.status,
                chunksCreated=len(chunks),
                message="Document successfully processed and indexed.",
                userId=user.id,
            )

        except DocumentProcessingException:
            logger.info("Deleting metadata for failed document '%s'", filename)
            self.document_repository.delete(doc_metadata)
            raise
        except Exception as exc:
            logger.error("Unexpected failure processing document '%s': %s", filename, exc)
            self.document_repository.delete(doc_metadata)
            raise DocumentProcessingException(f"Failed to index document: {exc}") from exc

    async def upload_multiple_documents(
        self, files: list[UploadFile], user: User
    ) -> list[DocumentResponseDto]:
        """Upload and index multiple documents sequentially."""
        results: list[DocumentResponseDto] = []
        for file in files:
            result = await self.upload_and_process(file, user)
            results.append(result)
        return results

    def get_documents_by_user(self, user: User) -> list[DocumentMetadataDto]:
        """List all documents owned by the authenticated user."""
        docs = self.document_repository.find_by_user_id_ordered(user.id)
        return [self.to_metadata_dto(doc) for doc in docs]

    def get_all_documents(self) -> list[DocumentMetadataDto]:
        """List all documents across all users (ADMIN only)."""
        docs = self.document_repository.find_all_ordered()
        return [self.to_metadata_dto(doc) for doc in docs]

    def get_document_by_id(self, document_id: UUID, user: User) -> DocumentMetadataDto:
        """Get metadata for a single document enforcing ownership or ADMIN role."""
        doc = self.document_repository.find_by_id(document_id)
        if doc is None:
            raise ResourceNotFoundException("Document with given id not found !!")

        if doc.user_id != user.id and user.role != Role.ADMIN:
            raise AuthorizationException("You do not have permission to access this document")

        return self.to_metadata_dto(doc)

    def delete_document(self, document_id: UUID, user: User) -> None:
        """Delete a document and purge its vectors from PGVector."""
        doc = self.document_repository.find_by_id(document_id)
        if doc is None:
            raise ResourceNotFoundException("Document with given id not found !!")

        if doc.user_id != user.id and user.role != Role.ADMIN:
            raise AuthorizationException("You do not have permission to delete this document")

        self.document_repository.delete(doc)

        try:
            deleted_count = self.embedding_service.delete_document_vectors(self.db, document_id)
            logger.info("Deleted %s vector chunks for document id %s", deleted_count, document_id)
        except Exception as exc:
            logger.warning("Could not delete vectors for document %s: %s", document_id, exc)

    def to_metadata_dto(self, doc: DocumentMetadata) -> DocumentMetadataDto:
        """Map DocumentMetadata ORM object to DocumentMetadataDto."""
        owner_username = doc.user.username if doc.user is not None else None
        owner_email = doc.user.email if doc.user is not None else None
        return DocumentMetadataDto(
            id=doc.id,
            filename=doc.filename,
            contentType=doc.content_type,
            fileSize=doc.file_size,
            totalPages=doc.total_pages,
            totalChunks=doc.total_chunks,
            status=doc.status,
            errorMessage=doc.error_message,
            createdAt=doc.created_at,
            updatedAt=doc.updated_at,
            userId=doc.user_id,
            ownerUsername=owner_username,
            ownerEmail=owner_email,
        )

