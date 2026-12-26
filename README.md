<div align="center">

  <img src="https://img.shields.io/badge/🧠_GENERATIVE_AI_&_RAG-INTELLIGENT_DOCUMENT_ENGINE-8B5CF6?style=for-the-badge&labelColor=0F172A" alt="Header Badge" />

  <h1>📚 𝚁𝙰𝙶𝙳𝚘𝚌</h1>

  <p>
    <b><i>Your Intelligent Document Assistant — Stop searching through pages. Start chatting with your knowledge base.</i></b>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Python_3.12+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12+" />
    <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/SQLAlchemy_+_Alembic-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy and Alembic" />
    <img src="https://img.shields.io/badge/Google_GenAI-4285F4?style=flat-square&logo=google&logoColor=white" alt="Google GenAI" />
    <img src="https://img.shields.io/badge/PostgreSQL_+_PGVector-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PGVector" />
    <img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker" />
    <img src="https://img.shields.io/badge/AWS_EC2-FF9900?style=flat-square&logo=amazonaws&logoColor=white" alt="AWS EC2" />
    <img src="https://img.shields.io/badge/Vercel-000000?style=flat-square&logo=vercel&logoColor=white" alt="Vercel" />
    <img src="https://img.shields.io/badge/React_19-20232A?style=flat-square&logo=react&logoColor=61DAFB" alt="React 19" />
  </p>

  <sub>
    <a href="#-what-is-ragdoc">🌟 Overview</a> •
    <a href="#-why-is-this-project-so-useful">💡 Key Benefits</a> •
    <a href="#-architecture--workflows">📐 Blueprints</a> •
    <a href="#-tech-stack--technologies-used">🛠️ Tech Stack</a> •
    <a href="#-core-features-summary">🚀 Core Features</a> •
    <a href="#%EF%B8%8F-cloud-deployment">☁️ Deployment</a> •
  </sub>

</div>

<br />

## 🌟 What is RAGDoc?

> **RAGDoc (Retrieval-Augmented Generation Document Assistant)** is a full-stack AI platform built with **Python + FastAPI + SQLAlchemy + PGVector + Google GenAI** and a **React 19 + TypeScript + Vite** frontend. Instead of manually combing through endless pages of dense PDFs, DOCX files, reports, and manuals, you can simply **"chat" with your files** in natural language.
>
> By leveraging **Retrieval-Augmented Generation (RAG)**, the platform goes far beyond basic <kbd>Ctrl</kbd> + <kbd>F</kbd> keyword matching. When you upload a document, RAGDoc extracts the text, splits it into overlapping semantic chunks, generates 3072-dimensional embeddings using **Google GenAI (`gemini-embedding-001`)**, and stores them inside **PostgreSQL + PGVector** for fast vector similarity search.

### 🔄 The 3-Step RAG Engine

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>🔍 1. Retrieve</h3>
      <p>Converts your natural-language question into a vector embedding via <code>EmbeddingService</code> and performs a cosine-similarity search in <b>PGVector</b> to pull the top-<i>k</i> relevant passages from your own uploaded files.</p>
    </td>
    <td width="33%" valign="top">
      <h3>🧬 2. Augment</h3>
      <p>Injects the retrieved document chunks (with filename and page metadata) alongside recent conversation history into a structured prompt inside <code>RagService</code>.</p>
    </td>
    <td width="33%" valign="top">
      <h3>✨ 3. Generate</h3>
      <p>Calls <b>Google GenAI (<code>gemini-2.5-flash</code>)</b> to stream or return a precise, citation-backed answer grounded strictly in your private documents.</p>
    </td>
  </tr>
</table>

Whether you are a student analyzing research papers, a developer navigating technical docs, or a professional reviewing legal contracts, **RAGDoc** acts as your dedicated AI research analyst.

---

## 💡 Why is this project so useful?

In a world overloaded with dense documentation, hunting down a single clause or metric wastes valuable hours. **RAGDoc** solves information overload through four core pillars:

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>⚡ 1. Instant Time Savings</h3>
      <p>Extract pinpoint answers and page citations from multi-page PDFs, Word documents, and markdown/CSV files in seconds instead of skimming chapters manually.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 2. Zero-Guesswork Accuracy</h3>
      <p>Unlike generic chatbots relying solely on training data, RAGDoc retrieves exact passages from your indexed chunks—drastically reducing <b>AI hallucinations</b>.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🛡️ 3. Enterprise-Grade Privacy</h3>
      <p>Your uploaded documents and chat threads are isolated per user and protected behind stateless <b>PyJWT authentication</b>, <b>Argon2/BCrypt</b> password hashing, and <b>Role-Based Access Control (RBAC)</b>.</p>
    </td>
    <td width="50%" valign="top">
      <h3>💬 4. Human-First Interaction</h3>
      <p>Ask follow-up questions with persistent conversation memory, stream responses in real time (SSE), inspect stored vector chunks, and run semantic similarity searches from an intuitive React UI.</p>
    </td>
  </tr>
</table>

---

## ⚙️ Architecture & Workflows

**RAGDoc** uses a local architecture with a clean layered backend (`API → Services → Repositories → Models`) across a **React 19 + Vite** frontend (`:3000`), **FastAPI** backend (`:8081`), and containerized **PostgreSQL 16 + PGVector** database (`:5434`).

### 🏛️ 1. Full Project Architecture

<div align="center">
  <img src="./Diagram/Architecture_diagram.png" alt="System Architecture" width="90%" />
</div>

> 📌 **What this shows:** The end-to-end Half-Docker topology connecting the **React 19 + Vite Frontend** (`localhost:3000`, proxying `/api`), the **FastAPI Backend** (`localhost:8081`), **Google GenAI APIs** (`gemini-2.5-flash` & `gemini-embedding-001`), and the Dockerized **PostgreSQL 16 + PGVector** container (`localhost:5434`).

<br />

### 🔐 2. JWT Authentication Flow

<div align="center">
  <img src="./Diagram/auth.png" alt="JWT Authentication Flow" width="90%" />
</div>

> 📌 **What this shows:** How user credentials are verified via `pwdlib` (supporting both **Argon2** and legacy **BCrypt** hashes) during `/api/v1/auth/register` and `/api/v1/auth/login` to issue a signed **HS256 JWT** (`PyJWT`), which FastAPI dependencies (`get_current_user`) validate on every protected request.

<br />

### 📄 3. Document Upload & Ingestion Pipeline

<div align="center">
  <img src="./Diagram/digestion-pipeline.png" alt="Ingestion Pipeline" width="90%" />
</div>

> 📌 **What this shows:** The document ingestion pipeline (`DocumentService`). Uploaded `.pdf`, `.docx`, `.txt`, `.md`, and `.csv` files are validated against `MAX_UPLOAD_SIZE_MB`, parsed into pages using **PyMuPDF (`pymupdf`)** and **`python-docx`**, split into overlapping chunks (`RAG_CHUNK_SIZE=700`, `RAG_CHUNK_OVERLAP=100`), embedded via `google-genai`, and stored across `document_metadata` and `vector_store` in PGVector.

<br />

### 🧠 4. RAG Workflow (Chatting with Docs)

<div align="center">
  <img src="./Diagram/rag-workflow.png" alt="Rag-workflow" width="90%" />
</div>

> 📌 **What this shows:** The real-time query lifecycle in `RagService`—converting the user's question into an embedding, running a user-scoped cosine-similarity search in **PGVector** to fetch top-$k$ chunks, combining those chunks with recent `chat_messages` history, and returning or streaming the grounded **Google GenAI** response alongside source citations.

<br />

### 💬 5. Conversation History Management

<div align="center">
  <img src="./Diagram/chat-history.png" alt="Conversation History Management" width="90%" />
</div>

> 📌 **What this shows:** How `ChatService` and `ChatRepository` persist multi-turn chat sessions (`conversations` and `chat_messages` tables) per user in PostgreSQL, enabling seamless thread switching, renaming, history loading, and deletion via `/api/v1/conversations`.

<br />

### 🗄️ 6. Entity-Relation (Database Schema)

<div align="center">
  <img src="./Diagram/entity-relation.png" alt="Entity-Relation" width="90%" />
</div>

> 📌 **What this shows:** The relational & vector schema managed by **Alembic** migrations (`0001_initial_schema.py`), connecting `users`, `document_metadata`, `conversations`, `chat_messages`, and `vector_store` (with `JSONB` chunk metadata and `Vector(3072)` embeddings).

<br />

### 🛡️ 7. Security & Role-Based Access Control (RBAC)

<div align="center">
  <img src="./Diagram/RBAC.png" alt="Security and Role Access Control" width="90%" />
</div>

> 📌 **What this shows:** Permission boundaries enforced by FastAPI dependencies (`require_admin`, `get_current_user`) ensuring standard `USER` accounts can only access and delete their own documents and chat sessions, while `ADMIN` accounts can manage users, promote/demote roles, and audit or remove any document across the system.

---

## 🛠️ Tech Stack & Technologies Used

<div align="center">

| Layer | Technology | Role in RAGDoc |
| :--- | :--- | :--- |
| 🎨 **Frontend UI** | ![React 19](https://img.shields.io/badge/React_19-20232A?style=flat-square&logo=react&logoColor=61DAFB) ![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white) | Type-safe SPA with Tailwind CSS v4, Zustand state management, streaming chat UI, chunk explorer, and Admin panel |
| ⚙️ **Backend Core** | ![Python](https://img.shields.io/badge/Python_3.12+-3776AB?style=flat-square&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white) | High-performance async/sync REST & SSE APIs, Pydantic v2 validation, and OpenAPI docs |
| 🧱 **ORM & Migrations** | ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy_2.0-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white) ![Alembic](https://img.shields.io/badge/Alembic-4B8BBE?style=flat-square) | Database modeling, Psycopg 3 PostgreSQL driver, and versioned schema migrations |
| 🧠 **AI & LLM Engine** | ![Google GenAI](https://img.shields.io/badge/Google_GenAI-4285F4?style=flat-square&logo=google&logoColor=white) | Prompt augmentation, `gemini-embedding-001` vector embeddings, and `gemini-2.5-flash` answer generation |
| 📄 **Document Parsing** | ![PyMuPDF](https://img.shields.io/badge/PyMuPDF-3776AB?style=flat-square) ![python-docx](https://img.shields.io/badge/python--docx-2B579A?style=flat-square) | Page-aware text extraction and overlapping chunking for `.pdf`, `.docx`, `.txt`, `.md`, and `.csv` |
| 🔐 **Security** | ![PyJWT](https://img.shields.io/badge/PyJWT-000000?style=flat-square&logo=jsonwebtokens&logoColor=white) ![Argon2](https://img.shields.io/badge/pwdlib_(Argon2_%2F_BCrypt)-10B981?style=flat-square) | Stateless JWT authentication and strict `USER` / `ADMIN` Role-Based Access Control |
| 🗄️ **Database & Vector Store** | ![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-4169E1?style=flat-square&logo=postgresql&logoColor=white) ![PGVector](https://img.shields.io/badge/PGVector-336791?style=flat-square&logo=postgresql&logoColor=white) | Relational storage (`users`, `document_metadata`, `conversations`, `chat_messages`) & `vector_store` similarity search |
| 🐳 **Cloud & Infra** | ![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?style=flat-square&logo=docker&logoColor=white) ![AWS EC2](https://img.shields.io/badge/AWS_EC2-FF9900?style=flat-square&logo=amazonaws&logoColor=white) ![Vercel](https://img.shields.io/badge/Vercel-000000?style=flat-square&logo=vercel&logoColor=white) | Deployed with **Vercel** (Frontend), **AWS EC2 + Docker** (FastAPI Backend, Caddy HTTPS, PostgreSQL + PGVector), plus local launcher scripts |

</div>

---

## 🚀 Core Features Summary

* 🔐 **Stateless Security & RBAC:** End-to-end `PyJWT` authentication, `Argon2` / `BCrypt` hashing via `pwdlib`, and `USER` vs `ADMIN` role enforcement.
* 📄 **Multi-Format Document Ingestion:** Extracts, cleans, and chunks `.pdf`, `.docx`, `.txt`, `.md`, and `.csv` files using PyMuPDF and `python-docx`.
* 🧠 **Context-Grounded RAG & Streaming:** Answers are anchored to your PGVector chunks with filename/page citations and real-time SSE streaming.
* 🔍 **Semantic Search & Chunk Explorer:** Query stored embeddings directly or inspect indexed document chunks in the UI.
* 🕒 **Persistent Chat Memory:** Create, rename, revisit, and manage conversation threads stored in PostgreSQL.


---

## ☁️ Cloud Deployment

RAGDoc is deployed in production using a split cloud architecture:

<div align="center">

| Component | Platform | Details |
| :--- | :--- | :--- |
| 🌐 **Frontend (React 19 + Vite)** | **Vercel** | Hosted globally on Vercel with SPA routing (`vercel.json`) and environment-based API routing (`VITE_API_URL`) |
| ⚙️ **Backend API (FastAPI)** | **AWS EC2 (Docker)** | Containerized Python FastAPI service (`docker-compose.ec2.yml`) pulling from Docker Hub with Alembic startup migrations |
| 🗄️ **Database & Vectors (PostgreSQL + PGVector)** | **AWS EC2 (Docker)** | Containerized `pgvector/pgvector:pg16` bound internally on EC2 with persistent Docker volume storage (`ytpgdata`) |
| 🔒 **HTTPS & Streaming Gateway** | **Caddy + `sslip.io`** | Automatic Let's Encrypt TLS termination on EC2 supporting up to 25 MB document uploads and unbuffered real-time SSE streaming |

</div>

---




