from typing import Optional

from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str  # user / assistant / system
    content: str


class AgentChatRequest(BaseModel):
    messages: list[ChatMessage]
    question_id: Optional[int] = None
    knowledge_point_id: Optional[int] = None
    # 可选：传入则续写已有会话（DB 持久化）；不传则登录用户自动新建一条会话
    conversation_id: Optional[int] = None
    session_key: Optional[str] = None


class ToolCall(BaseModel):
    tool_name: str
    tool_args: dict
    result: Optional[str] = None


class AgentChatResponse(BaseModel):
    reply: str
    conversation_id: Optional[int] = None
    tool_calls: list[ToolCall] = []
    cards: list[dict] = []
    canvas: Optional[str] = None
    points_awarded: int = 0
