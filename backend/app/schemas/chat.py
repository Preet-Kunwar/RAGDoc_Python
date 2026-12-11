from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.models.chat_message import MessageType


class CitationDto(BaseModel):
    """Citation / matched chunk DTO matching Java CitationDto."""

    documentId: UUID | None = None
    fileName: str = "Unknown"
    chunkIndex: int | None = None
    pageNumber: int | None = None
    snippet: str
    similarityScore: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatRequestDto(BaseModel):
    """Chat query/stream request DTO matching Java ChatRequestDto."""

    question: str
    documentId: UUID | None = None
    topK: int | None = None
    minSimilarity: float | None = None
    conversationId: str | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Question cannot be empty")
        return value


class ChatResponseDto(BaseModel):
    """Chat query response DTO matching Java ChatResponseDto."""

    answer: str
    conversationId: str
    citations: list[CitationDto]
    responseTimeMs: int


class SearchRequestDto(BaseModel):
    """Vector similarity search request DTO matching Java SearchRequestDto."""

    query: str
    documentId: UUID | None = None
    topK: int | None = None
    similaritySearch: float | None = None

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Query cannot be empty")
        return value


class SearchResultDto(BaseModel):
    """Vector similarity search response DTO matching Java SearchResultDto."""

    query: str
    totalMatches: int
    matches: list[CitationDto]


class ConversationDto(BaseModel):
    """Conversation summary DTO matching Java ConversationDto."""

    id: str
    title: str
    createdAt: datetime
    updatedAt: datetime


class ChatMessageDto(BaseModel):
    """Chat message DTO matching Java ChatMessageDto."""

    id: int
    conversationId: str
    messageType: MessageType
    content: str
    createdAt: datetime

