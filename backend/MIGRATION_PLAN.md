# RAGDoc Migration Plan: Java Spring Boot to Python FastAPI

## 1. Overview

This document maps the existing **RAGDoc** Java 21 + Spring Boot backend to an equivalent **Python 3.12+ + FastAPI** backend while keeping the existing **React 19 + Vite** frontend completely unchanged.

---

## 2. Existing Architecture Summary

### 2.1 Existing Java Components
- **Entry Point:** `RagdocBackendApplication.java` (server port `8081`)
- **Configuration:**
  - `application.yaml` / `application-dev.yml`: PostgreSQL connection, Google GenAI chat & embedding (`3072` dimensions), PGVector (`vector_store` table in `public` schema, `COSINE_DISTANCE`), multipart max upload `25MB`, RAG chunking (`chunk-size: 700`, `top-k: 5`, `similarity-threshold: 0.0`), CORS, JWT (`expiration: 3600000` ms).
  - `SecurityConfig.java` & `JwtAuthenticationFilter.java`: Stateless JWT auth, BCrypt password hashing, role-based access (`USER`, `ADMIN`), public routes `/api/v1/auth/**`, `/v3/api-docs/**`, `/swagger-ui/**`.
  - `ProjectConfig.java`: `ChatClient` with DocMind/RAGDoc system prompt + `MessageChatMemoryAdvisor`, OpenAPI spec.
  - `CorsConfig.java`: CORS for `/api/**`.
- **Entities (PostgreSQL Tables):**
  - `users` (`id`, `username`, `password`, `role`, `email`)
  - `document_metadata` (`id` UUID, `filename`, `content_type`, `file_size`, `total_pages`, `total_chunks`, `status`, `error_message`, `created_at`, `updated_at`, `user_id`)
  - `conversations` (`id` String/UUID, `user_id`, `title`, `created_at`, `updated_at`)
  - `chat_messages` (`id` BIGINT, `conversation_id`, `message_type`, `content`, `created_at`)
  - `vector_store` (PGVector table: `id` UUID, `content` TEXT, `metadata` JSON/JSONB, `embedding` vector(3072))
- **Services:**
  - `UserService`, `CustomUserDetailService`, `JwtService`
  - `DocumentParserService` (PDFBox `PagePdfDocumentReader` + Apache Tika `TikaDocumentReader`)
  - `DocumentIngestionService` (`TokenTextSplitter`, metadata enrichment, `VectorStore.add`)
  - `DocumentMetadataService` (upload, multi-upload, list user/all, get by ID, delete metadata + vectors)
  - `RagService` (similarity search filtered by `userId` and optional `documentId`, prompt augmentation, chat generation & SSE streaming, citation mapping)
  - `ConversationService` & `JpaChatMemory` (conversation history, last 10 messages memory window, delete)

### 2.2 Frontend Dependencies (`frontend/ragdoc-frontend`)
- **API Base:** `/api/v1` (proxied by Vite dev server to `http://localhost:8081`)
- **Auth:** `POST /api/v1/auth/login`, `POST /api/v1/auth/register`; stores JWT in Zustand + `localStorage` (`docmind-auth`), sends `Authorization: Bearer <token>`, redirects to `/login` on `401`.
- **Documents:** `POST /api/v1/documents/upload`, `POST /api/v1/documents/upload-multiple`, `GET /api/v1/documents/user`, `GET /api/v1/documents`, `GET /api/v1/documents/{id}`, `DELETE /api/v1/documents/{id}`.
- **Chat & Search:** `POST /api/v1/chat/query`, `POST /api/v1/chat/stream` (SSE `data:<chunk>\n\n` terminated by `data:[DONE]\n\n`), `POST /api/v1/chat/search/similarity`.
- **Conversations:** `GET /api/v1/conversations`, `GET /api/v1/conversations/{conversationId}/messages`, `DELETE /api/v1/conversations/{conversationId}`.

---

## 3. Feature Mapping (Java Spring Boot -> Python FastAPI)

| Java Spring Boot Component | Python FastAPI Equivalent | Notes |
|---|---|---|
| `RagdocBackendApplication` | `app/main.py` | FastAPI app with CORS, exception handlers, lifespan, `/api/v1` router |
| `AppProperties` / `application-dev.yml` | `app/core/config.py` | `pydantic-settings` loading `.env` |
| `SecurityConfig` + `JwtAuthenticationFilter` | `app/core/security.py` + `app/core/dependencies.py` | PyJWT (`HS256`) + `pwdlib` (Argon2 + BCrypt verification) + `Depends(get_current_user)` |
| JPA Entities (`User`, `DocumentMetadata`, `Conversation`, `ChatMessage`) | `app/models/*.py` | SQLAlchemy 2.0 ORM models matching existing table and column names |
| Hibernate `ddl-auto: update` | `alembic/` (`migrations/`) | Alembic migrations preserving existing tables and `vector_store` |
| DTOs (`src/main/java/.../dto/*`) | `app/schemas/*.py` | Pydantic v2 schemas preserving exact camelCase JSON keys |
| Spring Data JPA Repositories | `app/repositories/*.py` | Clean repository classes wrapping SQLAlchemy `Session` queries |
| `DocumentParserService` | `app/utils/document_parser.py` | PyMuPDF (`fitz`) for PDFs, `python-docx` for `.docx`, UTF-8 reader for `.txt`/`.md`/`.csv` |
| `TokenTextSplitter` + `DocumentIngestionService` | `app/utils/text_chunker.py` + `app/services/document_service.py` | Token/character-aware chunker with configurable chunk size & overlap |
| Spring AI Google GenAI Embedding + `PgVectorStore` | `app/services/embedding_service.py` | `google-genai` SDK (`embed_content`) + SQLAlchemy/pgvector `vector_store` table (`3072` dims) |
| `RagService` (`Retrieve -> Augment -> Generate`) | `app/services/rag_service.py` | Modular 3-stage pipeline + SSE streaming + `google-genai` |
| `ConversationService` + `JpaChatMemory` | `app/services/chat_service.py` | Conversation CRUD + last-N message history context |
| `GlobalExceptionHandler` | `app/main.py` exception handlers | Matches `ApiResponse` error format (`success: false`, `message`, `data`, `timestamp`) |

---

## 4. API Endpoint Mapping

| Existing Spring Boot API | New FastAPI API | Method | Auth | Compatibility |
|---|---|---|---|---|
| `/api/v1/auth/login` | `/api/v1/auth/login` | `POST` | Public | Compatible |
| `/api/v1/auth/register` | `/api/v1/auth/register` | `POST` | Public | Compatible |
| `/api/v1/documents/upload` | `/api/v1/documents/upload` | `POST` | `USER` / `ADMIN` | Compatible |
| `/api/v1/documents/upload-multiple` | `/api/v1/documents/upload-multiple` | `POST` | `USER` / `ADMIN` | Compatible |
| `/api/v1/documents/user` | `/api/v1/documents/user` | `GET` | `USER` / `ADMIN` | Compatible |
| `/api/v1/documents` | `/api/v1/documents` | `GET` | `ADMIN` | Compatible |
| `/api/v1/documents/{id}` | `/api/v1/documents/{id}` | `GET` | `USER` (owner) / `ADMIN` | Compatible (added ownership check) |
| `/api/v1/documents/{id}` | `/api/v1/documents/{id}` | `DELETE` | `USER` (owner) / `ADMIN` | Compatible (added ownership check) |
| `/api/v1/chat/query` | `/api/v1/chat/query` | `POST` | `USER` / `ADMIN` | Compatible |
| `/api/v1/chat/stream` | `/api/v1/chat/stream` | `POST` | `USER` / `ADMIN` | Compatible (SSE `data:<chunk>\n\n` + `data:[DONE]\n\n`) |
| `/api/v1/chat/search/similarity` | `/api/v1/chat/search/similarity` | `POST` | `USER` / `ADMIN` | Compatible |
| `/api/v1/conversations` | `/api/v1/conversations` | `GET` | `USER` / `ADMIN` | Compatible |
| `/api/v1/conversations/{conversationId}/messages` | `/api/v1/conversations/{conversationId}/messages` | `GET` | `USER` (owner) / `ADMIN` | Compatible |
| `/api/v1/conversations/{conversationId}` | `/api/v1/conversations/{conversationId}` | `DELETE` | `USER` (owner) / `ADMIN` | Compatible |
| *(new)* | `/api/v1/users/me` | `GET` | `USER` / `ADMIN` | New helper endpoint |
| *(new)* | `/api/v1/admin/users` | `GET` | `ADMIN` | New admin endpoint |
| *(new)* | `/api/v1/admin/users/{user_id}/role` | `PATCH` | `ADMIN` | New admin endpoint |
| *(new)* | `/api/v1/admin/documents` | `GET` | `ADMIN` | New admin alias |
| *(new)* | `/api/v1/health` | `GET` | Public | Health check |

---

## 5. Database Schema Compatibility Notes

- Preserves exact PostgreSQL table names and column names from Hibernate/Spring Boot:
  - `users`: `id`, `username`, `password`, `role`, `email`
  - `document_metadata`: `id` (UUID), `filename`, `content_type`, `file_size`, `total_pages`, `total_chunks`, `status`, `error_message`, `created_at`, `updated_at`, `user_id`
  - `conversations`: `id` (VARCHAR), `user_id`, `title`, `created_at`, `updated_at`
  - `chat_messages`: `id`, `conversation_id`, `message_type`, `content`, `created_at`
  - `vector_store`: `id` (UUID), `content` (TEXT), `metadata` (JSONB/JSON), `embedding` (`vector(3072)`)
- Note on `vector_store`: Spring AI uses `dimensions: 3072` with `index-type: NONE` because standard pgvector HNSW/IVFFlat `vector` indexes cap at 2000 dimensions. Cosine distance (`<=>`) works directly without an index or with `halfvec` if indexed later. We preserve `vector(3072)` so existing vectors remain 100% compatible.

