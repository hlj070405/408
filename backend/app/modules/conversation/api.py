"""对话 API：列表 / 详情 / 删除。"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.conversation.dao import ConversationDAO
from app.modules.conversation.models import Conversation

router = APIRouter(prefix="/conversations", tags=["对话"])


# ---------- Schemas ----------

class ConversationBrief(BaseModel):
    id: int
    title: Optional[str]
    session_key: Optional[str]
    created_at: str
    updated_at: str


class MessageItem(BaseModel):
    id: int
    role: str
    content: str
    meta: Optional[dict] = None
    created_at: str


class ConversationDetail(BaseModel):
    id: int
    title: Optional[str]
    session_key: Optional[str]
    messages: list[MessageItem]
    created_at: str
    updated_at: str


def _build_message_item(m) -> "MessageItem":
    return MessageItem(
        id=m.id,
        role=m.role,
        content=m.content or "",
        meta=dict(m.meta) if m.meta else None,
        created_at=m.created_at.isoformat(),
    )


# ---------- Routes ----------

@router.get("", response_model=list[ConversationBrief], summary="我的对话列表")
async def list_my_conversations(
    limit: int = 20,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    rows = await ConversationDAO(db).list_conversations(user_id, limit=limit)
    return [
        ConversationBrief(
            id=r.id,
            title=r.title,
            session_key=r.session_key,
            created_at=r.created_at.isoformat(),
            updated_at=r.updated_at.isoformat(),
        )
        for r in rows
    ]


@router.get("/{conversation_id}", response_model=ConversationDetail, summary="对话详情")
async def get_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    conv = await ConversationDAO(db).get_with_messages(conversation_id)
    if not conv or conv.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="对话不存在")
    return ConversationDetail(
        id=conv.id,
        title=conv.title,
        session_key=conv.session_key,
        created_at=conv.created_at.isoformat(),
        updated_at=conv.updated_at.isoformat(),
        messages=[_build_message_item(m) for m in conv.messages],
    )


@router.delete("/{conversation_id}", status_code=204, summary="删除对话")
async def delete_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
    ).scalar_one_or_none()
    if not row or row.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="对话不存在")
    await db.delete(row)
    await db.commit()
    return None
