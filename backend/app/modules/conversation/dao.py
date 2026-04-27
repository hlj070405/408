from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.conversation.models import Conversation, ConversationMessage


class ConversationDAO:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create(
        self,
        user_id: int,
        session_key: Optional[str],
        title: Optional[str] = None,
    ) -> Conversation:
        if session_key:
            row = (
                await self.db.execute(
                    select(Conversation).where(
                        Conversation.user_id == user_id,
                        Conversation.session_key == session_key,
                    )
                )
            ).scalar_one_or_none()
            if row:
                return row
        conv = Conversation(user_id=user_id, session_key=session_key, title=title)
        self.db.add(conv)
        await self.db.flush()
        await self.db.refresh(conv)
        return conv

    async def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
        meta: Optional[dict] = None,
    ) -> ConversationMessage:
        msg = ConversationMessage(
            conversation_id=conversation_id,
            role=role,
            content=content,
            meta=meta,
        )
        self.db.add(msg)
        await self.db.flush()
        await self.db.refresh(msg)
        return msg

    async def list_messages(self, conversation_id: int) -> list[ConversationMessage]:
        rows = (
            await self.db.execute(
                select(ConversationMessage)
                .where(ConversationMessage.conversation_id == conversation_id)
                .order_by(ConversationMessage.id)
            )
        ).scalars().all()
        return list(rows)

    async def list_conversations(self, user_id: int, limit: int = 20) -> list[Conversation]:
        rows = (
            await self.db.execute(
                select(Conversation)
                .where(Conversation.user_id == user_id)
                .order_by(Conversation.updated_at.desc())
                .limit(limit)
            )
        ).scalars().all()
        return list(rows)

    async def get_last_user_message(self, conversation_id: int) -> Optional[str]:
        """返回最近一条 user 消息的内容，用于去重。"""
        row = (
            await self.db.execute(
                select(ConversationMessage.content)
                .where(
                    ConversationMessage.conversation_id == conversation_id,
                    ConversationMessage.role == "user",
                )
                .order_by(ConversationMessage.id.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        return row

    async def get_with_messages(self, conversation_id: int) -> Optional[Conversation]:
        row = (
            await self.db.execute(
                select(Conversation)
                .options(selectinload(Conversation.messages))
                .where(Conversation.id == conversation_id)
            )
        ).scalar_one_or_none()
        return row
