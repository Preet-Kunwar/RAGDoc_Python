from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.chat import (
    ChatRequestDto,
    ChatResponseDto,
    SearchRequestDto,
    SearchResultDto,
)
from app.schemas.common import ApiResponse, build_success_response
from app.services.rag_service import RagService

router = APIRouter(prefix="/chat", tags=["Chat Management"])


@router.post(
    "/query",
    response_model=ApiResponse[ChatResponseDto],
    status_code=status.HTTP_200_OK,
)
def ask_question(
    request: ChatRequestDto,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Ask a question against all documents or a specific document with citations."""
    rag_service = RagService(db)
    result = rag_service.ask_question(request, current_user)
    return build_success_response(data=result.model_dump(mode="json"), message=None)


@router.post("/stream")
def stream_question(
    request: ChatRequestDto,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Stream real-time Q&A answer tokens via Server-Sent Events (SSE)."""
    rag_service = RagService(db)
    event_stream = rag_service.stream_question_sse(request, current_user)
    return StreamingResponse(
        event_stream,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/search/similarity",
    response_model=ApiResponse[SearchResultDto],
    status_code=status.HTTP_200_OK,
)
def search_similar(
    request: SearchRequestDto,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Perform semantic similarity search on stored document vectors."""
    rag_service = RagService(db)
    results = rag_service.search_similar_chunks(request, current_user)
    return build_success_response(data=results.model_dump(mode="json"), message=None)

