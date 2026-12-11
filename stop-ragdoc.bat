@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo   RAGDoc - Stopping PostgreSQL Container
echo ==========================================
echo (Database volume ytpgdata will be preserved.)

docker-compose down
if errorlevel 1 (
    echo [ERROR] Failed to stop PostgreSQL container.
    pause
    exit /b 1
)

echo PostgreSQL container stopped cleanly.
echo Note: Close the Backend and Frontend terminal windows (or press Ctrl+C) to stop local servers.
pause
