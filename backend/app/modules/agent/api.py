from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.agent.schemas import AgentChatRequest, AgentChatResponse
from app.modules.agent.service import AgentService

router = APIRouter(prefix="/agent", tags=["AI 助教"])


@router.post("/chat", response_model=AgentChatResponse, summary="AI 答疑对话")
async def agent_chat(
    req: AgentChatRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await AgentService(db).chat(req)
