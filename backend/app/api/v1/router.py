from fastapi import APIRouter
from sqlalchemy import text

from app.api.v1.endpoints import admin, auth, chat, conversations, documents, users
from app.database.connection import SessionLocal

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(documents.router)
api_router.include_router(chat.router)
api_router.include_router(conversations.router)
api_router.include_router(admin.router)


@api_router.get("/health", tags=["Health"])
def health_check() -> dict:
    """Health check endpoint verifying API and database connectivity."""
    db_status = "ok"
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    finally:
        db.close()

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "service": "ragdoc-backend",
        "database": db_status,
    }

