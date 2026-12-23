from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.document import DocumentMetadata, DocumentStatus


class DocumentRepository:
    """Repository for DocumentMetadata database operations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, document: DocumentMetadata) -> DocumentMetadata:
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def find_by_id(self, document_id: UUID) -> DocumentMetadata | None:
        statement = select(DocumentMetadata).where(DocumentMetadata.id == document_id)
        return self.db.scalar(statement)

    def find_by_id_and_user_id(self, document_id: UUID, user_id: int) -> DocumentMetadata | None:
        statement = select(DocumentMetadata).where(
            DocumentMetadata.id == document_id,
            DocumentMetadata.user_id == user_id,
        )
        return self.db.scalar(statement)

    def find_by_user_id_ordered(self, user_id: int) -> list[DocumentMetadata]:
        statement = (
            select(DocumentMetadata)
            .where(DocumentMetadata.user_id == user_id)
            .order_by(DocumentMetadata.created_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def find_all_ordered(self) -> list[DocumentMetadata]:
        statement = (
            select(DocumentMetadata)
            .options(joinedload(DocumentMetadata.user))
            .order_by(DocumentMetadata.created_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def find_by_status(self, status: DocumentStatus) -> list[DocumentMetadata]:
        statement = select(DocumentMetadata).where(DocumentMetadata.status == status)
        return list(self.db.scalars(statement).all())

    def delete(self, document: DocumentMetadata) -> None:
        self.db.delete(document)
        self.db.commit()

