from collections.abc import Iterator
import logging
import time
from uuid import UUID
import uuid

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BadRequestException
from app.models.chat_message import ChatMessage, MessageType
from app.models.user import User
from app.schemas.chat import (
    ChatRequestDto,
    ChatResponseDto,
    CitationDto,
    SearchRequestDto,
    SearchResultDto,
)
from app.services.chat_service import ChatService
from app.services.embedding_service import EmbeddingService, RetrievedChunk, embedding_service

logger = logging.getLogger(__name__)


class RagService:
    """
    Modular 3-stage Retrieval-Augmented Generation (RAG) pipeline:
    1. Retrieve: Embed query and search PGVector for top-K user-owned chunks.
    2. Augment: Construct structured system instructions, context, and chat history.
    3. Generate: Call Google GenAI for grounded responses (standard or streaming).
    """

    def __init__(
        self,
        db: Session,
        embedder: EmbeddingService | None = None,
        genai_client: genai.Client | None = None,
    ) -> None:
        self.db = db
        self.embedding_service = embedder if embedder is not None else embedding_service
        self.chat_service = ChatService(db)
        self._genai_client = genai_client

    def get_genai_client(self) -> genai.Client:
        """Return or initialize the Google GenAI client."""
        if self._genai_client is None:
            if not settings.gemini_api_key:
                raise BadRequestException(
                    "GEMINI_API_KEY is not configured. Please set it in your .env file."
                )
            self._genai_client = genai.Client(api_key=settings.gemini_api_key)
        return self._genai_client

    # ── Stage 1: Retrieve ────────────────────────────────────────────────────

    def retrieve_relevant_chunks(
        self,
        query: str,
        user: User,
        document_id: UUID | None = None,
        top_k: int | None = None,
        min_similarity: float | None = None,
    ) -> list[RetrievedChunk]:
        """Generate a query embedding and retrieve top-K matching chunks from PGVector."""
        effective_top_k = top_k if (top_k is not None and top_k > 0) else settings.rag_top_k
        effective_min_similarity = (
            min_similarity
            if min_similarity is not None
            else settings.rag_similarity_threshold
        )

        try:
            query_embedding = self.embedding_service.generate_embedding(query)
            chunks = self.embedding_service.search_similar_chunks(
                db=self.db,
                query_embedding=query_embedding,
                user_id=user.id,
                document_id=document_id,
                top_k=effective_top_k,
                min_similarity=effective_min_similarity,
            )
            logger.info(
                "Retrieved %s chunks for query '%s' (scoped docId=%s)",
                len(chunks),
                query,
                document_id,
            )
            return chunks
        except Exception as exc:
            logger.error("Vector similarity search failed for query '%s': %s", query, exc)
            return []

    # ── Stage 2: Augment ─────────────────────────────────────────────────────

    def build_context_string(self, chunks: list[RetrievedChunk]) -> str:
        """Format retrieved chunks into a readable context block with source labels."""
        if not chunks:
            return ""

        formatted_blocks: list[str] = []
        for chunk in chunks:
            file_name = str(chunk.metadata.get("fileName", "Unknown File"))
            page_number = chunk.metadata.get("pageNumber", "N/A")
            block = f"[Source: {file_name} | Page: {page_number}]\n{chunk.content}"
            formatted_blocks.append(block)

        return "\n\n---\n\n".join(formatted_blocks)

    def build_system_instruction(self, context_text: str) -> str:
        """Build the system instruction grounding the assistant in retrieved context."""
        if context_text.strip():
            context_section = context_text
        else:
            context_section = "No relevant document excerpts were found for this query."

        return (
            "You are RAGDoc, an intelligent, versatile, and helpful AI document assistant.\n\n"
            "Instructions:\n"
            "1. Document-Grounded Q&A: Use the provided Document Context as your primary source of truth. "
            "Cite document names and page numbers when available.\n"
            "2. Grounding & Honesty: Do NOT invent facts, numbers, clauses, or details that are not supported "
            "by the provided Document Context. If the Document Context does not contain enough information to answer "
            "a document-specific question, clearly state that the uploaded documents do not contain that information.\n"
            "3. General Conversation: For simple greetings or general questions unrelated to specific document claims, "
            "respond politely and helpfully while being transparent about what is or is not in the documents.\n"
            "4. Format: Respond clearly in Markdown.\n\n"
            "Document Context:\n"
            "---------------------\n"
            f"{context_section}\n"
            "---------------------\n"
        )

    def build_conversation_contents(
        self, history: list[ChatMessage], current_question: str
    ) -> list[types.Content]:
        """Build multi-turn GenAI content messages from chat history plus current question."""
        contents: list[types.Content] = []

        for msg in history:
            if msg.message_type == MessageType.ASSISTANT:
                role = "model"
            else:
                role = "user"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg.content)],
                )
            )

        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=current_question)],
            )
        )
        return contents

    # ── Stage 3: Generate ────────────────────────────────────────────────────

    def generate_answer(
        self,
        system_instruction: str,
        contents: list[types.Content],
    ) -> str:
        """Send the augmented prompt to Google GenAI and return the generated text."""
        client = self.get_genai_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
        )

        try:
            response = client.models.generate_content(
                model=settings.gemini_chat_model,
                contents=contents,
                config=config,
            )
            return response.text or ""
        except genai_errors.APIError as exc:
            logger.error("Google GenAI API error (%s): %s", exc.code, exc.message)
            if exc.code == 429:
                raise BadRequestException(
                    "AI service rate limit reached. Please try again in a moment."
                ) from exc
            raise BadRequestException(f"AI service error: {exc.message}") from exc
        except Exception as exc:
            logger.error("Unexpected error generating AI response: %s", exc)
            raise BadRequestException(f"Failed to generate response: {exc}") from exc

    def stream_answer_chunks(
        self,
        system_instruction: str,
        contents: list[types.Content],
    ) -> Iterator[str]:
        """Stream answer tokens from Google GenAI."""
        client = self.get_genai_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
        )

        try:
            stream = client.models.generate_content_stream(
                model=settings.gemini_chat_model,
                contents=contents,
                config=config,
            )
            for chunk in stream:
                if chunk.text:
                    yield chunk.text
        except genai_errors.APIError as exc:
            logger.error("Google GenAI streaming API error (%s): %s", exc.code, exc.message)
            if exc.code == 429:
                raise BadRequestException(
                    "AI service rate limit reached. Please try again in a moment."
                ) from exc
            raise BadRequestException(f"AI service error: {exc.message}") from exc
        except Exception as exc:
            logger.error("Unexpected error streaming AI response: %s", exc)
            raise BadRequestException(f"Failed to stream response: {exc}") from exc

    # ── Orchestrators (Public Service Methods) ───────────────────────────────

    def ask_question(self, request: ChatRequestDto, user: User) -> ChatResponseDto:
        """Execute full RAG pipeline (Retrieve -> Augment -> Generate) and persist chat."""
        start_time = time.monotonic()

        conversation_id = request.conversationId or str(uuid.uuid4())
        self.chat_service.ensure_conversation_exists(
            conversation_id=conversation_id,
            user=user,
            question=request.question,
        )

        # 1. Retrieve
        relevant_chunks = self.retrieve_relevant_chunks(
            query=request.question,
            user=user,
            document_id=request.documentId,
            top_k=request.topK,
            min_similarity=request.minSimilarity,
        )
        citations = [self.map_to_citation(chunk) for chunk in relevant_chunks]

        # 2. Augment
        context_text = self.build_context_string(relevant_chunks)
        system_instruction = self.build_system_instruction(context_text)
        history = self.chat_service.get_recent_messages(
            conversation_id, limit=settings.chat_memory_limit
        )
        contents = self.build_conversation_contents(history, request.question)

        # 3. Generate
        answer = self.generate_answer(system_instruction, contents)

        # Persist conversation turn
        self.chat_service.save_conversation_turn(
            conversation_id=conversation_id,
            user_question=request.question,
            assistant_answer=answer,
        )

        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        return ChatResponseDto(
            answer=answer,
            conversationId=conversation_id,
            citations=citations,
            responseTimeMs=elapsed_ms,
        )

    def stream_question_sse(self, request: ChatRequestDto, user: User) -> Iterator[str]:
        """Execute RAG pipeline and yield Server-Sent Events compatible with React ChatView."""
        conversation_id = request.conversationId or str(uuid.uuid4())
        self.chat_service.ensure_conversation_exists(
            conversation_id=conversation_id,
            user=user,
            question=request.question,
        )

        # 1. Retrieve
        relevant_chunks = self.retrieve_relevant_chunks(
            query=request.question,
            user=user,
            document_id=request.documentId,
            top_k=request.topK,
            min_similarity=request.minSimilarity,
        )

        # 2. Augment
        context_text = self.build_context_string(relevant_chunks)
        system_instruction = self.build_system_instruction(context_text)
        history = self.chat_service.get_recent_messages(
            conversation_id, limit=settings.chat_memory_limit
        )
        contents = self.build_conversation_contents(history, request.question)

        # 3. Generate (stream)
        accumulated_parts: list[str] = []
        for token_chunk in self.stream_answer_chunks(system_instruction, contents):
            accumulated_parts.append(token_chunk)
            yield format_sse_event(token_chunk)

        full_answer = "".join(accumulated_parts)
        if full_answer:
            self.chat_service.save_conversation_turn(
                conversation_id=conversation_id,
                user_question=request.question,
                assistant_answer=full_answer,
            )

        yield "data:[DONE]\n\n"

    def search_similar_chunks(
        self, request: SearchRequestDto, user: User
    ) -> SearchResultDto:
        """Perform semantic similarity search across user's indexed document vectors."""
        matched_chunks = self.retrieve_relevant_chunks(
            query=request.query,
            user=user,
            document_id=request.documentId,
            top_k=request.topK,
            min_similarity=request.similaritySearch,
        )
        citations = [self.map_to_citation(chunk) for chunk in matched_chunks]

        return SearchResultDto(
            query=request.query,
            totalMatches=len(citations),
            matches=citations,
        )

    def map_to_citation(self, chunk: RetrievedChunk) -> CitationDto:
        """Convert a RetrievedChunk into a CitationDto matching Java CitationDto."""
        meta = chunk.metadata or {}

        doc_id: UUID | None = None
        raw_doc_id = meta.get("documentId")
        if raw_doc_id is not None:
            try:
                doc_id = UUID(str(raw_doc_id))
            except ValueError:
                doc_id = None

        chunk_index: int | None = None
        raw_chunk_index = meta.get("chunkIndex")
        if isinstance(raw_chunk_index, (int, float)):
            chunk_index = int(raw_chunk_index)

        page_number: int | None = None
        raw_page = meta.get("pageNumber")
        if raw_page is None:
            raw_page = meta.get("page_number")
        if isinstance(raw_page, (int, float)):
            page_number = int(raw_page)

        return CitationDto(
            documentId=doc_id,
            fileName=str(meta.get("fileName", "Unknown")),
            chunkIndex=chunk_index,
            pageNumber=page_number,
            snippet=chunk.content,
            similarityScore=round(float(chunk.similarity_score), 6),
            metadata=meta,
        )


def format_sse_event(data: str) -> str:
    """
    Format a chunk as an SSE event matching Spring WebFlux Flux<String> output.
    Note: No space is added after 'data:' because ChatView.tsx uses line.slice(5).
    """
    lines = data.split("\n")
    prefixed_lines = [f"data:{line}" for line in lines]
    return "\n".join(prefixed_lines) + "\n\n"

