from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import (
    AuthenticationException,
    AuthorizationException,
    BadRequestException,
    DocumentProcessingException,
    ResourceNotFoundException,
)
from app.database.base import Base
from app.database.connection import engine, ensure_pgvector_extension
import app.models  # noqa: F401 - register SQLAlchemy models before create_all
from app.schemas.common import build_error_response

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize PGVector extension and database tables safely on startup."""
    try:
        ensure_pgvector_extension()
        Base.metadata.create_all(bind=engine)
        logger.info("Database connection and schema verified.")
    except Exception as exc:
        logger.warning("Database initialization skipped or deferred: %s", exc)
    yield


app = FastAPI(
    title="RAGDoc — Your Intelligent Document Assistant",
    description=(
        "FastAPI backend for RAGDoc: multi-format document ingestion, "
        "PGVector embeddings with Google GenAI, and conversational RAG Q&A."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

# Configure CORS matching Spring Boot CorsConfig
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins(),
    allow_credentials=True,
    allow_methods=settings.get_allowed_methods(),
    allow_headers=settings.get_allowed_headers(),
)


# ── Global Exception Handlers (matching Spring GlobalExceptionHandler) ───────


@app.exception_handler(ResourceNotFoundException)
async def handle_not_found(request: Request, exc: ResourceNotFoundException) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=build_error_response(message=exc.message, data=None),
    )


@app.exception_handler(DocumentProcessingException)
async def handle_document_processing(
    request: Request, exc: DocumentProcessingException
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=build_error_response(
            message=f"Failed to process document: {exc.message}",
            data=None,
        ),
    )


@app.exception_handler(AuthenticationException)
async def handle_authentication(
    request: Request, exc: AuthenticationException
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content=build_error_response(message=exc.message, data=None),
    )


@app.exception_handler(AuthorizationException)
async def handle_authorization(
    request: Request, exc: AuthorizationException
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content=build_error_response(message=exc.message, data=None),
    )


@app.exception_handler(BadRequestException)
async def handle_bad_request(request: Request, exc: BadRequestException) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=build_error_response(message=exc.message, data=None),
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors: dict[str, str] = {}
    for err in exc.errors():
        loc = err.get("loc", [])
        field_name = str(loc[-1]) if loc else "request"
        errors[field_name] = str(err.get("msg", "Invalid value"))

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=build_error_response(message="Validation Failed", data=errors),
    )


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=build_error_response(message=str(exc.detail), data=None),
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unexpected error occurred: %s", exc, exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=build_error_response(
            message=f"An unexpected error occurred: {exc}",
            data=None,
        ),
    )


app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root() -> dict:
    """Root info endpoint."""
    return {
        "name": "RAGDoc — Your Intelligent Document Assistant",
        "status": "running",
        "docs": "/docs",
    }

