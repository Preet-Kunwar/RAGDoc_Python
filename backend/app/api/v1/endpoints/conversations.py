from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.chat import ChatMessageDto, ConversationDto
from app.schemas.common import ApiResponse, build_success_response
from app.services.chat_service import ChatService

router = APIRouter(prefix="/conversations", tags=["Conversation Management"])


@router.get(
    "",
    response_model=ApiResponse[list[ConversationDto]],
    status_code=status.HTTP_200_OK,
)
def get_all_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Get all conversations for the authenticated user ordered by updatedAt desc."""
    chat_service = ChatService(db)
    conversations = chat_service.get_conversations_for_user(current_user)
    return build_success_response(
        data=[conv.model_dump(mode="json") for conv in conversations],
        message=None,
    )


@router.get(
    "/{conversation_id}/messages",
    response_model=ApiResponse[list[ChatMessageDto]],
    status_code=status.HTTP_200_OK,
)
def get_messages_for_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Get all messages for a specific conversation owned by the current user."""
    chat_service = ChatService(db)
    messages = chat_service.get_messages_for_conversation(conversation_id, current_user)
    return build_success_response(
        data=[msg.model_dump(mode="json") for msg in messages],
        message=None,
    )


@router.delete(
    "/{conversation_id}",
    response_model=ApiResponse[None],
    status_code=status.HTTP_200_OK,
)
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Delete a conversation and all its messages."""
    chat_service = ChatService(db)
    chat_service.delete_conversation(conversation_id, current_user)
    return build_success_response(
        data=None,
        message="Conversation deleted successfully.",
    )

