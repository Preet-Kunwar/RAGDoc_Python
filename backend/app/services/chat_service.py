from datetime import datetime
import logging

from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationException, ResourceNotFoundException
from app.models.chat_message import ChatMessage, MessageType
from app.models.chat_session import Conversation
from app.models.role import Role
from app.models.user import User
from app.repositories.chat_repository import ChatRepository
from app.schemas.chat import ChatMessageDto, ConversationDto

logger = logging.getLogger(__name__)


class ChatService:
    """Service for managing chat conversations and persisted messages."""

    def __init__(self, db: Session) -> None:
        self.chat_repository = ChatRepository(db)

    def ensure_conversation_exists(
        self, conversation_id: str, user: User, question: str
    ) -> Conversation:
        """Fetch an existing user conversation or create a new one."""
        existing = self.chat_repository.find_conversation_by_id(conversation_id)
        if existing is not None:
            if existing.user_id != user.id:
                raise AuthorizationException(
                    "You do not have permission to access this conversation"
                )
            return existing

        cleaned = question.strip()
        if len(cleaned) > 50:
            title = cleaned[:47] + "..."
        else:
            title = cleaned or "New Chat"

        now = datetime.now()
        conversation = Conversation(
            id=conversation_id,
            user_id=user.id,
            title=title,
            created_at=now,
            updated_at=now,
        )
        return self.chat_repository.save_conversation(conversation)

    def get_recent_messages(self, conversation_id: str, limit: int = 10) -> list[ChatMessage]:
        """Return the last N messages in chronological order for prompt memory."""
        return self.chat_repository.find_last_n_messages(conversation_id, limit)

    def save_conversation_turn(
        self, conversation_id: str, user_question: str, assistant_answer: str
    ) -> None:
        """Save both the user's question and assistant's response to PostgreSQL."""
        now = datetime.now()
        user_msg = ChatMessage(
            conversation_id=conversation_id,
            message_type=MessageType.USER,
            content=user_question,
            created_at=now,
        )
        self.chat_repository.save_message(user_msg)

        assistant_msg = ChatMessage(
            conversation_id=conversation_id,
            message_type=MessageType.ASSISTANT,
            content=assistant_answer,
            created_at=datetime.now(),
        )
        self.chat_repository.save_message(assistant_msg)

        conversation = self.chat_repository.find_conversation_by_id(conversation_id)
        if conversation is not None:
            self.chat_repository.touch_conversation(conversation)

    def get_conversations_for_user(self, user: User) -> list[ConversationDto]:
        """Return all conversations owned by the authenticated user."""
        conversations = self.chat_repository.find_conversations_by_user_id(user.id)
        return [self.to_conversation_dto(conv) for conv in conversations]

    def get_messages_for_conversation(
        self, conversation_id: str, user: User
    ) -> list[ChatMessageDto]:
        """Return all messages in a conversation after checking ownership."""
        conversation = self.chat_repository.find_conversation_by_id(conversation_id)
        if conversation is None:
            raise ResourceNotFoundException(
                f"Conversation not found with id: {conversation_id}"
            )

        if conversation.user_id != user.id and user.role != Role.ADMIN:
            raise ResourceNotFoundException(
                f"Conversation not found with id: {conversation_id}"
            )

        messages = self.chat_repository.find_messages_by_conversation_id(conversation_id)
        return [self.to_chat_message_dto(msg) for msg in messages]

    def delete_conversation(self, conversation_id: str, user: User) -> None:
        """Delete a conversation and all its messages after checking ownership."""
        conversation = self.chat_repository.find_conversation_by_id(conversation_id)
        if conversation is None:
            raise ResourceNotFoundException(
                f"Conversation not found with id: {conversation_id}"
            )

        if conversation.user_id != user.id and user.role != Role.ADMIN:
            raise ResourceNotFoundException(
                f"Conversation not found with id: {conversation_id}"
            )

        self.chat_repository.delete_conversation(conversation)
        logger.info("Deleted conversation %s for user %s", conversation_id, user.username)

    def to_conversation_dto(self, conversation: Conversation) -> ConversationDto:
        return ConversationDto(
            id=conversation.id,
            title=conversation.title,
            createdAt=conversation.created_at,
            updatedAt=conversation.updated_at,
        )

    def to_chat_message_dto(self, message: ChatMessage) -> ChatMessageDto:
        return ChatMessageDto(
            id=message.id,
            conversationId=message.conversation_id,
            messageType=message.message_type,
            content=message.content,
            createdAt=message.created_at,
        )

