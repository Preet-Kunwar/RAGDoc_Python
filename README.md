# RAGDoc — Your Intelligent Document Assistant

Full-stack Retrieval-Augmented Generation (RAG) Document Assistant built with **Python + FastAPI + SQLAlchemy + PGVector + Google GenAI** on the backend and **React 19 + TypeScript + Vite** on the frontend.

- **Database (PostgreSQL + PGVector):** Runs in Docker
- **Backend (FastAPI):** Runs locally on your PC (`http://localhost:8081`)
- **Frontend (React + Vite):** Runs locally on your PC (`http://localhost:3000`)

## Project Structure

```
ragdoc-project/
├── backend/                  # Python 3.12+ FastAPI backend
│   ├── app/                  # Application code (API, services, repositories, models, schemas, utils)
│   ├── migrations/           # Alembic database migrations
│   ├── tests/                # Pytest test suite
│   ├── alembic.ini
│   ├── create_admin.py       # CLI helper to create/promote ADMIN users
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── ragdoc-frontend/      # React 19 + TypeScript + Vite frontend
├── docker-compose.yml        # PostgreSQL 16 + PGVector container
├── init.sql                  # Enables pgvector & uuid-ossp extensions
├── start-ragdoc.bat          # Windows launcher (Docker DB + local backend & frontend)
├── stop-ragdoc.bat           # Stops Docker PostgreSQL container (preserves data)
├── .env.example              # Root environment template
└── README.md
```

## Technology Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy, Alembic, Pydantic
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, Zustand
- **Database & Vector Store:** PostgreSQL 16 + PGVector (Docker)
- **AI & Embeddings:** Google GenAI SDK (`google-genai`)
- **Document Parsing:** PyMuPDF (`pymupdf`), `python-docx`
- **Auth & RBAC:** JWT (`PyJWT`) + `pwdlib` (Argon2 & BCrypt) with `USER` and `ADMIN` roles

## Quick Launch on Windows

1. Ensure **Docker Desktop** is running and `.env` exists at the repository root (copy from `.env.example` and set `GEMINI_API_KEY` and `JWT_SECRET`).
2. Double-click **`start-ragdoc.bat`** — it starts PostgreSQL in Docker, runs Alembic migrations, and launches both the FastAPI backend and React Vite frontend on your PC.
3. To stop the Docker database container (preserving your data), double-click **`stop-ragdoc.bat`** and close the backend/frontend terminal windows.

## Manual Setup Instructions

1. **Start PostgreSQL + PGVector in Docker:**
   ```bash
   docker-compose up -d
   ```

2. **Run Database Migrations & FastAPI Backend on PC:**
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate        # Windows (or: source .venv/bin/activate on Linux/macOS)
   pip install -r requirements.txt
   alembic upgrade head
   uvicorn app.main:app --host 0.0.0.0 --port 8081 --reload
   ```

3. **Run the React Frontend on PC:**
   ```bash
   cd frontend/ragdoc-frontend
   npm install
   npm run dev
   ```
   Open http://localhost:3000 (API docs at http://localhost:8081/docs).

4. **Create an Admin Account (for the RBAC Admin Panel):**
   ```bash
   cd backend
   .venv\Scripts\python.exe create_admin.py --username admin --email admin@example.com --password yourpassword
   ```
   Or promote an already registered user:
   ```bash
   cd backend
   .venv\Scripts\python.exe create_admin.py --username existing_username
   ```

5. **Stop Docker Database (keeps `ytpgdata` volume):**
   ```bash
   docker-compose down
   ```

## Documentation & Tests

- Architecture & Endpoint Mapping: [backend/MIGRATION_PLAN.md](backend/MIGRATION_PLAN.md)
- Backend Setup Guide: [backend/README.md](backend/README.md)
- Run Backend Tests:
  ```bash
  cd backend
  pytest tests -v
  ```

## Production Deployment (Vercel Frontend + AWS EC2 Backend & DB)

1. **Deploy Database + Backend on AWS EC2 first:**
   - Open inbound TCP port `8081` (and `22` for SSH) in your EC2 Security Group. Keep `5432`/`5434` closed publicly.
   - Create `.env` on EC2 from `.env.example` (`GEMINI_API_KEY`, `JWT_SECRET`, `DB_PASSWORD`, and `CORS_ALLOWED_ORIGINS=*`).
   - Start PostgreSQL + FastAPI backend in Docker:
     ```bash
     docker-compose -f docker-compose.ec2.yml up --build -d
     ```
   - Verify `http://<EC2_PUBLIC_IP>:8081/api/v1/health`.
   - Create an admin account inside the container:
     ```bash
     docker exec -it rag-doc-backend python create_admin.py --username admin --email admin@example.com --password yourpassword
     ```

2. **Deploy Frontend on Vercel second:**
   - Replace `YOUR_EC2_PUBLIC_IP` in [frontend/ragdoc-frontend/vercel.json](frontend/ragdoc-frontend/vercel.json) with your EC2 Public IP.
   - Deploy `frontend/ragdoc-frontend` as the Root Directory on Vercel.
   - *(Note: If you later add HTTPS on EC2, you can set `VITE_API_URL=https://your-ec2-domain/api/v1` in Vercel Environment Variables.)*

3. **Restrict CORS on EC2:**
   - Set `CORS_ALLOWED_ORIGINS=https://your-app.vercel.app,http://localhost:3000` in EC2 `.env` and run `docker-compose -f docker-compose.ec2.yml up -d`.
