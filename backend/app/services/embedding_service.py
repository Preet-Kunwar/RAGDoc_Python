from dataclasses import dataclass
import logging
import math
from typing import Any
from uuid import UUID
import uuid

from google import genai
from google.genai import types
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import DocumentProcessingException
from app.models.vector_chunk import VectorChunk

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    """Represents a chunk returned by PGVector similarity search."""

    content: str
    metadata: dict[str, Any]
    similarity_score: float


class EmbeddingService:
    """Service for generating Google GenAI embeddings and querying PGVector."""

    def __init__(self) -> None:
        self._client: genai.Client | None = None

    def get_client(self) -> genai.Client:
        """Create or return the Google GenAI client."""
        if not settings.gemini_api_key:
            raise DocumentProcessingException(
                "GEMINI_API_KEY is not configured. Please set it in your .env file."
            )
        if self._client is None:
            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client

    def generate_embedding(self, text_value: str) -> list[float]:
        """Generate an embedding vector for a single string."""
        embeddings = self.generate_embeddings([text_value])
        return embeddings[0]

    def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        """Generate embedding vectors for a list of texts in batches."""
        if not texts:
            return []

        client = self.get_client()
        all_embeddings: list[list[float]] = []
        batch_size = 50

        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            try:
                response = client.models.embed_content(
                    model=settings.gemini_embedding_model,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        output_dimensionality=settings.embedding_dimensions
                    ),
                )
            except Exception as exc:
                logger.error("Google GenAI embedding failed: %s", exc)
                raise DocumentProcessingException(
                    f"Failed to generate embeddings: {exc}"
                ) from exc

            if not response.embeddings or len(response.embeddings) != len(batch):
                raise DocumentProcessingException(
                    "Embedding API returned an unexpected number of vectors"
                )

            for item in response.embeddings:
                all_embeddings.append(list(item.values))

        return all_embeddings

    def store_chunks(
        self,
        db: Session,
        texts: list[str],
        metadatas: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> None:
        """Persist document chunks, metadata, and embeddings into vector_store."""
        for content, metadata, embedding in zip(texts, metadatas, embeddings):
            row = VectorChunk(
                id=uuid.uuid4(),
                content=content,
                chunk_metadata=metadata,
                embedding=embedding,
            )
            db.add(row)
        db.commit()

    def delete_document_vectors(self, db: Session, document_id: UUID) -> int:
        """Delete all vector chunks belonging to a specific document ID."""
        doc_id_str = str(document_id)

        if db.bind is not None and db.bind.dialect.name == "postgresql":
            result = db.execute(
                text("DELETE FROM vector_store WHERE metadata->>'documentId' = :doc_id"),
                {"doc_id": doc_id_str},
            )
            db.commit()
            return result.rowcount or 0

        # Fallback for SQLite unit testing
        rows = list(db.scalars(select(VectorChunk)).all())
        deleted = 0
        for row in rows:
            meta = row.chunk_metadata or {}
            if str(meta.get("documentId")) == doc_id_str:
                db.delete(row)
                deleted += 1
        db.commit()
        return deleted

    def search_similar_chunks(
        self,
        db: Session,
        query_embedding: list[float],
        user_id: int,
        document_id: UUID | None = None,
        top_k: int = 5,
        min_similarity: float = 0.0,
    ) -> list[RetrievedChunk]:
        """Search PGVector for the most similar chunks owned by the given user."""
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            return self._search_postgres(
                db=db,
                query_embedding=query_embedding,
                user_id=user_id,
                document_id=document_id,
                top_k=top_k,
                min_similarity=min_similarity,
            )

        return self._search_python_fallback(
            db=db,
            query_embedding=query_embedding,
            user_id=user_id,
            document_id=document_id,
            top_k=top_k,
            min_similarity=min_similarity,
        )

    def _search_postgres(
        self,
        db: Session,
        query_embedding: list[float],
        user_id: int,
        document_id: UUID | None,
        top_k: int,
        min_similarity: float,
    ) -> list[RetrievedChunk]:
        """Execute PGVector cosine similarity search directly in PostgreSQL."""
        vector_literal = "[" + ",".join(str(x) for x in query_embedding) + "]"
        params: dict[str, Any] = {
            "query_vec": vector_literal,
            "user_id": str(user_id),
            "top_k": top_k,
        }

        where_clauses = ["metadata->>'userId' = :user_id"]
        if document_id is not None:
            where_clauses.append("metadata->>'documentId' = :document_id")
            params["document_id"] = str(document_id)

        if min_similarity > 0.0:
            where_clauses.append(
                "(1.0 - (embedding <=> CAST(:query_vec AS vector))) >= :min_similarity"
            )
            params["min_similarity"] = min_similarity

        where_sql = " AND ".join(where_clauses)
        sql = text(
            f"""
            SELECT
                content,
                metadata,
                (1.0 - (embedding <=> CAST(:query_vec AS vector))) AS similarity_score
            FROM vector_store
            WHERE {where_sql}
            ORDER BY embedding <=> CAST(:query_vec AS vector) ASC
            LIMIT :top_k
            """
        )

        rows = db.execute(sql, params).mappings().all()
        results: list[RetrievedChunk] = []
        for row in rows:
            meta = dict(row["metadata"] or {})
            score = float(row["similarity_score"]) if row["similarity_score"] is not None else 0.0
            results.append(
                RetrievedChunk(
                    content=row["content"] or "",
                    metadata=meta,
                    similarity_score=score,
                )
            )
        return results

    def _search_python_fallback(
        self,
        db: Session,
        query_embedding: list[float],
        user_id: int,
        document_id: UUID | None,
        top_k: int,
        min_similarity: float,
    ) -> list[RetrievedChunk]:
        """In-memory cosine similarity fallback for non-Postgres unit tests."""
        rows = list(db.scalars(select(VectorChunk)).all())
        scored: list[RetrievedChunk] = []

        for row in rows:
            meta = dict(row.chunk_metadata or {})
            if str(meta.get("userId")) != str(user_id):
                continue
            if document_id is not None and str(meta.get("documentId")) != str(document_id):
                continue
            if not row.embedding:
                continue

            score = cosine_similarity(query_embedding, list(row.embedding))
            if min_similarity > 0.0 and score < min_similarity:
                continue

            scored.append(
                RetrievedChunk(
                    content=row.content or "",
                    metadata=meta,
                    similarity_score=score,
                )
            )

        scored.sort(key=lambda item: item.similarity_score, reverse=True)
        return scored[:top_k]


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two numeric vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0

    dot_product = 0.0
    norm_a = 0.0
    norm_b = 0.0

    for a, b in zip(vec_a, vec_b):
        dot_product += a * b
        norm_a += a * a
        norm_b += b * b

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return dot_product / (math.sqrt(norm_a) * math.sqrt(norm_b))


embedding_service = EmbeddingService()

