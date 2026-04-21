"""AgentService：封装 LangGraph 的一次性调用（非流式）与流式迭代。"""
from __future__ import annotations

import json
from typing import AsyncIterator, Optional

from langchain_core.messages import AIMessage, ToolMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agent.graph import build_graph, build_initial_messages
from app.modules.agent.schemas import (
    AgentChatRequest,
    AgentChatResponse,
    ToolCall,
)


class AgentService:
    def __init__(self, db: AsyncSession, user_id: Optional[int] = None):
        self.db = db
        self.user_id = user_id

    # -------- 非流式：用于调试和非 UI 场景 --------

    async def chat(self, req: AgentChatRequest) -> AgentChatResponse:
        graph = build_graph(self.db, self.user_id)
        initial = build_initial_messages([m.model_dump() for m in req.messages])

        final_state = await graph.ainvoke(
            {
                "messages": initial,
                "question_id": req.question_id,
                "knowledge_point_id": req.knowledge_point_id,
                "user_id": self.user_id,
            }
        )

        messages = final_state["messages"]
        # 收集 tool_calls（LLM 触发的工具调用及其结果）
        tool_calls: list[ToolCall] = []
        tool_results_by_id: dict[str, str] = {}
        for m in messages:
            if isinstance(m, ToolMessage):
                tool_results_by_id[m.tool_call_id] = (
                    m.content if isinstance(m.content, str) else json.dumps(m.content, ensure_ascii=False)
                )
        for m in messages:
            if isinstance(m, AIMessage) and m.tool_calls:
                for tc in m.tool_calls:
                    tool_calls.append(
                        ToolCall(
                            tool_name=tc["name"],
                            tool_args=tc["args"] or {},
                            result=tool_results_by_id.get(tc["id"]),
                        )
                    )

        # 最终回答：最后一条 AIMessage（无 tool_calls）
        reply = ""
        for m in reversed(messages):
            if isinstance(m, AIMessage) and not m.tool_calls:
                reply = m.content if isinstance(m.content, str) else str(m.content)
                break

        return AgentChatResponse(
            reply=reply,
            tool_calls=tool_calls,
            rag_results=[],  # 兼容字段；详情见 tool_calls
        )

    # -------- 流式：SSE 给前端逐 token 吐出 --------

    async def stream_events(self, req: AgentChatRequest) -> AsyncIterator[str]:
        """按 SSE 格式 yield 事件字符串。事件类型：
        - token: LLM 输出增量
        - tool_call_start: 工具被调用
        - tool_call_end: 工具返回
        - end: 对话结束
        """
        graph = build_graph(self.db, self.user_id)
        initial = build_initial_messages([m.model_dump() for m in req.messages])

        inputs = {
            "messages": initial,
            "question_id": req.question_id,
            "knowledge_point_id": req.knowledge_point_id,
            "user_id": self.user_id,
        }

        async for event in graph.astream_events(inputs, version="v2"):
            kind = event["event"]
            name = event.get("name", "")

            # LLM 输出 token 流
            if kind == "on_chat_model_stream":
                chunk = event["data"].get("chunk")
                text = getattr(chunk, "content", "") if chunk is not None else ""
                if text:
                    yield _sse("token", {"text": text})

            # 工具调用开始
            elif kind == "on_tool_start":
                yield _sse("tool_call_start", {
                    "name": name,
                    "args": event["data"].get("input"),
                })

            # 工具调用结束
            elif kind == "on_tool_end":
                output = event["data"].get("output")
                yield _sse("tool_call_end", {
                    "name": name,
                    "output": _to_jsonable(output),
                })

        yield _sse("end", {})


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _to_jsonable(obj):
    try:
        json.dumps(obj, ensure_ascii=False)
        return obj
    except (TypeError, ValueError):
        return str(obj)
