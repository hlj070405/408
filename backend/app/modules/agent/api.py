from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id_optional
from app.modules.agent.schemas import AgentChatRequest, AgentChatResponse
from app.modules.agent.service import AgentService

router = APIRouter(prefix="/agent", tags=["AI 助教"])


@router.post("/chat", response_model=AgentChatResponse, summary="AI 答疑对话（非流式）")
async def agent_chat(
    req: AgentChatRequest,
    user_id: Optional[int] = Depends(get_current_user_id_optional),
    db: AsyncSession = Depends(get_db),
):
    """一次性返回完整回答。LangGraph 会自行决定是否调用工具（相似题检索 / 个人笔记 / 错题历史）。
    匿名用户也可使用，但用户笔记/错题类工具会返回空。
    """
    return await AgentService(db, user_id=user_id).chat(req)


@router.post("/chat/stream", summary="AI 答疑对话（SSE 流式）")
async def agent_chat_stream(
    req: AgentChatRequest,
    user_id: Optional[int] = Depends(get_current_user_id_optional),
    db: AsyncSession = Depends(get_db),
):
    """SSE 流式返回。每行格式 `data: {json}\n\n`，JSON 含 type 字段：
    - `conversation_id`: 会话 ID {id}
    - `token`: LLM 输出增量 {text}
    - `tool_call_start`: 调用工具 {name, args}
    - `tool_call_end`: 工具返回 {name, output}
    - `canvas`: 白板更新 {markdown}
    - `card`: 富交互卡片
    - `points`: 积分奖励 {delta, reason}
    - `end`: 对话结束 {conversation_id}
    """
    service = AgentService(db, user_id=user_id)
    return StreamingResponse(
        service.stream_events(req),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
