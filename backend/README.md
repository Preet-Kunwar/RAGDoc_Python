# RAGDoc Backend (Python + FastAPI)

**RAGDoc — Your Intelligent Document Assistant**

This is the Python 3.12+ / FastAPI backend for RAGDoc, migrated from Java 21 + Spring Boot while preserving full API and database schema compatibility with the existing React 19 + Vite frontend and PostgreSQL + PGVector database.

## Architecture

```
backend/
├── app/
│   ├── main.py                  # FastAPI app, CORS, lifespan, exception handlers
│   ├── core/                    # Config, JWT + Argon2/BCrypt security, dependencies
│   ├── database/                # SQLAlchemy engine, session factory, Base
│   ├── models/                  # ORM models (users, document_metadata, conversations, chat_messages, vector_store)
│   ├── schemas/                 # Pydantic request/response DTOs
│   ├── repositories/            # Database query classes
│   ├── services/                # Business logic (auth, user, document, embedding, RAG, chat)
│   ├── api/v1/                  # Versioned REST endpoints and router
│   └── utils/                   # Document parser (PyMuPDF, python-docx) & text chunker
├── migrations/                  # Alembic database migrations
├── tests/                       # Pytest test suite
├── alembic.ini
├── requirements.txt
└── .env.example
```

## Local Setup (Database in Docker + Backend & Frontend on PC)

### 1. Start PostgreSQL + PGVector with Docker

From the repository root:

```bash
docker-compose up -d
```

### 2. Configure Environment Variables

Copy `backend/.env.example` to `backend/.env` (or use the root `.env`) and set:
- `GEMINI_API_KEY`
- `JWT_SECRET` (at least 32 characters)
- Database variables (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`)

### 3. Create Virtual Environment & Install Dependencies

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 4. Run Database Migrations

```bash
alembic upgrade head
```

### 5. Run the FastAPI Server

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8081 --reload
```

API docs are available at:
- Swagger UI: http://localhost:8081/docs
- ReDoc: http://localhost:8081/redoc

### 6. Run the Existing React Frontend

In another terminal (without modifying any frontend files):

```bash
cd frontend/ragdoc-frontend
npm install
npm run dev
```

Frontend runs on http://localhost:3000 and proxies `/api` to `http://localhost:8081`.

## Running Tests

```bash
cd backend
pytest tests -v
```

## Creating an Admin User (RBAC)

```bash
cd backend
python create_admin.py --username admin --email admin@example.com --password yourpassword
```

Or promote an existing user:

```bash
python create_admin.py --username existing_username
```

