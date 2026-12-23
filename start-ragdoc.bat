@echo off
setlocal
cd /d "%~dp0"

echo ========================================================
echo   RAGDoc - Starting DB (Docker) + Backend & Frontend (PC)
echo ========================================================

if not exist ".env" (
    echo [ERROR] .env file not found!
    echo Copy .env.example to .env and set GEMINI_API_KEY and JWT_SECRET first.
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop is not running. Please start Docker Desktop and try again.
    pause
    exit /b 1
)

echo [1/3] Starting PostgreSQL + PGVector in Docker...
docker-compose up -d
if errorlevel 1 (
    echo [ERROR] Failed to start PostgreSQL container.
    pause
    exit /b 1
)

echo [2/3] Running Alembic migrations and starting FastAPI backend (port 8081)...
start "RAGDoc Backend (FastAPI)" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m alembic upgrade head && .venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8081 --reload"

echo [3/3] Starting React Vite frontend (port 3000)...
start "RAGDoc Frontend (Vite)" cmd /k "cd /d "%~dp0frontend\ragdoc-frontend" && npm run dev"

echo.
echo Services starting:
echo   PostgreSQL (Docker): localhost:5434 (db: ragdoc)
echo   Backend (PC):        http://localhost:8081/docs
echo   Frontend (PC):       http://localhost:3000
echo.
timeout /t 3 /nobreak >nul
start "" http://localhost:3000
pause
