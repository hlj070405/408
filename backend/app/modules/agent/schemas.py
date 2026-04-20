from typing import Optional

from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str  # user / assistant / system
    content: str


class AgentChatRequest(BaseModel):
    messages: list[ChatMessage]
    question_id: Optional[int] = None  # 关联题目（刷题答疑场景）
    knowledge_point_id: Optional[int] = None


class ToolCall(BaseModel):
    tool_name: str
    tool_args: dict
    result: Optional[str] = None


class AgentChatResponse(BaseModel):
    reply: str
    tool_calls: list[ToolCall] = []
    rag_results: list[dict] = []  # 召回的知识片段
