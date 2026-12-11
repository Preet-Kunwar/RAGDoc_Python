from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.chat_message import ChatMessage
from app.models.chat_session import Conversation


class ChatRepository:
    """Repository for Conversation and ChatMessage database operations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_conversations_by_user_id(self, user_id: int) -> list[Conversation]:
        statement = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def find_conversation_by_id(self, conversation_id: str) -> Conversation | None:
        statement = select(Conversation).where(Conversation.id == conversation_id)
        return self.db.scalar(statement)

    def find_conversation_by_id_and_user_id(
        self, conversation_id: str, user_id: int
    ) -> Conversation | None:
        statement = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
        return self.db.scalar(statement)

    def save_conversation(self, conversation: Conversation) -> Conversation:
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def touch_conversation(self, conversation: Conversation) -> Conversation:
        conversation.updated_at = datetime.now()
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def delete_conversation(self, conversation: Conversation) -> None:
        self.db.delete(conversation)
        self.db.commit()

    def find_messages_by_conversation_id(self, conversation_id: str) -> list[ChatMessage]:
        statement = (
            select(ChatMessage)
            .where(ChatMessage.conversation_id == conversation_id)
            .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        )
        return list(self.db.scalars(statement).all())

    def find_last_n_messages(self, conversation_id: str, limit: int) -> list[ChatMessage]:
        statement = (
            select(ChatMessage)
            .where(ChatMessage.conversation_id == conversation_id)
            .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
            .limit(limit)
        )
        messages = list(self.db.scalars(statement).all())
        messages.reverse()
        return messages

    def save_message(self, message: ChatMessage) -> ChatMessage:
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def delete_messages_by_conversation_id(self, conversation_id: str) -> None:
        statement = delete(ChatMessage).where(ChatMessage.conversation_id == conversation_id)
        self.db.execute(statement)
        self.db.commit()

