"""AgentService：封装 LangGraph 的一次性调用 + SSE 流式，并持久化对话。

设计：
- 每个登录用户每次 /chat 若未带 conversation_id/session_key 则新建 Conversation
- 本轮对话结束后把新增的 message 追加到 conversation_messages
- 匿名用户不持久化
"""
from __future__ import annotations

import json
from typing import AsyncIterator, Optional

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agent.graph import build_graph, build_initial_messages
from app.modules.agent.schemas import (
    AgentChatRequest,
    AgentChatResponse,
    ToolCall,
)
from app.modules.conversation.dao import ConversationDAO


class AgentService:
    def __init__(self, db: AsyncSession, user_id: Optional[int] = None):
        self.db = db
        self.user_id = user_id

    # ---------- 对话持久化 ----------

    async def _ensure_conversation(self, req: AgentChatRequest) -> Optional[int]:
        if self.user_id is None:
            return None
        dao = ConversationDAO(self.db)
        if req.conversation_id:
            # 信任前端传入；后续扩展可加归属校验
            return req.conversation_id
        conv = await dao.get_or_create(
            user_id=self.user_id,
            session_key=req.session_key,
            title=_derive_title(req.messages),
        )
        return conv.id

    async def _persist_new_messages(
        self, conversation_id: int, old_len: int, final_messages: list[BaseMessage]
    ) -> None:
        """把 graph 运行后新增的 messages（跳过前 old_len 条）写入 DB。
        skip SystemMessage（那是上下文注入产物，不是用户/AI 对话）。
        """
        dao = ConversationDAO(self.db)
        new_ones = final_messages[old_len:]
        for m in new_ones:
            role, content, meta = _encode_message(m)
            if role is None:
                continue
            await dao.add_message(conversation_id, role, content, meta)

    # ---------- 非流式 ----------

    async def chat(self, req: AgentChatRequest) -> AgentChatResponse:
        conversation_id = await self._ensure_conversation(req)
        graph = build_graph(self.db, self.user_id)
        initial = build_initial_messages([m.model_dump() for m in req.messages])
        old_len = len(initial)

        final_state = await graph.ainvoke(
            {
                "messages": initial,
                "question_id": req.question_id,
                "user_id": self.user_id,
            }
        )
        messages: list[BaseMessage] = final_state["messages"]

        # 持久化新增消息
        if conversation_id is not None:
            await self._persist_new_messages(conversation_id, old_len, messages)

        # 抽取 tool_calls 用于返回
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

        reply = ""
        for m in reversed(messages):
            if isinstance(m, AIMessage) and not m.tool_calls:
                reply = m.content if isinstance(m.content, str) else str(m.content)
                break

        return AgentChatResponse(
            reply=reply, tool_calls=tool_calls, conversation_id=conversation_id
        )

    # ---------- SSE 流式 ----------

    async def stream_events(self, req: AgentChatRequest) -> AsyncIterator[str]:
        conversation_id = await self._ensure_conversation(req)
        graph = build_graph(self.db, self.user_id)
        initial = build_initial_messages([m.model_dump() for m in req.messages])
        old_len = len(initial)

        inputs = {
            "messages": initial,
            "question_id": req.question_id,
            "user_id": self.user_id,
        }

        if conversation_id is not None:
            yield _sse("meta", {"conversation_id": conversation_id})

        final_messages: list[BaseMessage] = []

        async for event in graph.astream_events(inputs, version="v2"):
            kind = event["event"]
            name = event.get("name", "")

            if kind == "on_chat_model_stream":
                chunk = event["data"].get("chunk")
                text = getattr(chunk, "content", "") if chunk is not None else ""
                if text:
                    yield _sse("token", {"text": text})
            elif kind == "on_tool_start":
                yield _sse("tool_call_start", {
                    "name": name,
                    "args": event["data"].get("input"),
                })
            elif kind == "on_tool_end":
                output = event["data"].get("output")
                yield _sse("tool_call_end", {
                    "name": name,
                    "output": _to_jsonable(output),
                })
            elif kind == "on_chain_end":
                data = event.get("data") or {}
                out = data.get("output")
                if isinstance(out, dict) and isinstance(out.get("messages"), list):
                    final_messages = out["messages"]

        # 持久化新增消息
        if conversation_id is not None and final_messages:
            try:
                await self._persist_new_messages(conversation_id, old_len, final_messages)
            except Exception as e:  # noqa: BLE001
                yield _sse("warn", {"msg": f"persist failed: {e}"})

        yield _sse("end", {"conversation_id": conversation_id})


# ---------- 辅助 ----------

def _derive_title(msgs) -> str:
    for m in msgs:
        if m.role == "user":
            return (m.content or "")[:40] or "新对话"
    return "新对话"


def _encode_message(m: BaseMessage) -> tuple[Optional[str], str, Optional[dict]]:
    """把 LangChain message 转成 DB 存储格式；SystemMessage 跳过（上下文注入产物）。"""
    if isinstance(m, SystemMessage):
        return None, "", None
    if isinstance(m, HumanMessage):
        return "user", str(m.content), None
    if isinstance(m, AIMessage):
        meta = None
        if m.tool_calls:
            meta = {"tool_calls": [
                {"id": tc["id"], "name": tc["name"], "args": tc.get("args") or {}}
                for tc in m.tool_calls
            ]}
        return "assistant", str(m.content), meta
    if isinstance(m, ToolMessage):
        return "tool", str(m.content), {"tool_call_id": m.tool_call_id, "name": m.name}
    return None, "", None


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _to_jsonable(obj):
    try:
        json.dumps(obj, ensure_ascii=False)
        return obj
    except (TypeError, ValueError):
        return str(obj)
