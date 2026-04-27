"""AgentService：封装 LangGraph 的一次性调用 + SSE 流式，并持久化对话。

设计：
- 每个登录用户每次 /chat 若未带 conversation_id/session_key 则新建 Conversation
- 本轮对话结束后把新增的 message 追加到 conversation_messages
- 匿名用户不持久化
- 正则抽取 AI 回复里的"给你N积分~"自动入账
"""
from __future__ import annotations

import copy
import json
import logging
import re
import time
from typing import AsyncIterator, Optional

from fastapi import HTTPException, status
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agent.graph import build_graph, build_initial_messages
from app.modules.agent.schemas import (
    AgentChatRequest,
    AgentChatResponse,
    ToolCall,
)
from app.modules.conversation.dao import ConversationDAO
from app.modules.conversation.models import Conversation
from app.modules.memory.worker import run_memory_mode
from app.modules.points.service import PointsService
from app.core.task_queue import enqueue

logger = logging.getLogger(__name__)

# 匹配 "给你 N 积分" / "给你N积分~" / "奖励你 5 积分" 等 AI 自主奖励
_POINTS_PATTERN = re.compile(r"给你\s*([1-9]\d{0,2})\s*积分")
_MAX_POINTS_PER_TURN = 50  # 单轮上限，防通胀

# 对话轮次截断：保留最近 N 轮（1轮 = 1 user + 1 assistant），更早的由记忆档案覆盖
_MAX_CONVERSATION_ROUNDS = 6


def _truncate_messages(messages: list[dict], max_rounds: int = _MAX_CONVERSATION_ROUNDS) -> list[dict]:
    """按轮次截断对话历史，保留最近 max_rounds 轮完整对话。
    
    一轮 = 1条 user + 紧跟的 assistant（可能多条，含 tool_calls）。
    记忆档案已在 load_context 节点注入，所以更早的对话不需要重复。
    """
    if len(messages) <= max_rounds * 3:  # 粗略判断，短对话不截断
        return messages
    
    # 从后往前数 user 消息，定位第 max_rounds 个 user 的位置作为截断起点
    user_count = 0
    should_truncate = False
    cutoff = 0
    for i in range(len(messages) - 1, -1, -1):
        if messages[i].get("role") == "user":
            user_count += 1
            if user_count == max_rounds:
                cutoff = i
                should_truncate = True
                break
    
    if not should_truncate or cutoff == 0:
        return messages
    
    truncated = messages[cutoff:]
    logger.info("[truncate] 截断对话: 原始=%d条, 保留=%d条 (最近%d轮)", len(messages), len(truncated), max_rounds)
    return truncated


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
            # 归属校验：必须是当前用户的会话才允许续写
            row = (
                await self.db.execute(
                    select(Conversation).where(Conversation.id == req.conversation_id)
                )
            ).scalar_one_or_none()
            if row is None:
                logger.warning("conversation_id=%s 不存在，自动新建会话 user_id=%s", req.conversation_id, self.user_id)
                conv = await dao.get_or_create(
                    user_id=self.user_id,
                    session_key=req.session_key,
                    title=_derive_title(req.messages),
                )
                await self.db.commit()
                return conv.id
            if row.user_id != self.user_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="对话不存在"
                )
            return row.id
        conv = await dao.get_or_create(
            user_id=self.user_id,
            session_key=req.session_key,
            title=_derive_title(req.messages),
        )
        await self.db.commit()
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

        # 持久化当前用户消息（在 graph 运行前）
        if conversation_id is not None:
            dao = ConversationDAO(self.db)
            for m in reversed(req.messages):
                if m.role == "user":
                    last_user_content = m.content
                    existing = await dao.get_last_user_message(conversation_id)
                    if existing is None or existing != last_user_content:
                        await dao.add_message(conversation_id, "user", last_user_content, None)
                    break

        graph = build_graph(self.db, self.user_id)
        truncated = _truncate_messages([m.model_dump() for m in req.messages])
        initial = build_initial_messages(truncated)
        old_len = len(initial)

        final_state = await graph.ainvoke(
            {
                "messages": initial,
                "question_id": req.question_id,
                "user_id": self.user_id,
                "cards": [],
                "canvas": None,
            }
        )
        messages: list[BaseMessage] = final_state["messages"]
        cards: list[dict] = final_state.get("cards") or []
        canvas: Optional[str] = final_state.get("canvas")

        # 持久化新增消息
        if conversation_id is not None:
            await self._persist_new_messages(conversation_id, old_len, messages)

        # 自动触发记忆整理（后台异步，不阻塞）
        if self.user_id is not None:
            snapshot = copy.deepcopy(messages)
            async def _mem_job(uid: int = self.user_id, snap: list[BaseMessage] = snapshot) -> None:
                await run_memory_mode(uid, snap)
            await enqueue(self.user_id, _mem_job)

        # 抽取 tool_calls：只看本轮新增的消息，避免把历史工具调用重复返给前端
        tool_calls = _extract_tool_calls(messages[old_len:])

        reply = _final_reply(messages)

        # 正则抽积分并入账
        points_awarded = await self._maybe_award_points(reply)

        return AgentChatResponse(
            reply=reply,
            tool_calls=tool_calls,
            cards=cards,
            canvas=canvas,
            conversation_id=conversation_id,
            points_awarded=points_awarded,
        )

    async def _maybe_award_points(self, reply: str) -> int:
        if self.user_id is None or not reply:
            return 0
        match = _POINTS_PATTERN.search(reply)
        if not match:
            return 0
        try:
            delta = int(match.group(1))
        except ValueError:
            return 0
        if delta <= 0:
            return 0
        delta = min(delta, _MAX_POINTS_PER_TURN)
        try:
            await PointsService(self.db).award(self.user_id, delta, "AI 奖励")
        except Exception:  # noqa: BLE001
            logger.exception("积分入账失败 user_id=%s delta=%s", self.user_id, delta)
            return 0
        return delta

    # ---------- SSE 流式 ----------

    async def stream_events(self, req: AgentChatRequest) -> AsyncIterator[str]:
        t_start = time.monotonic()
        conversation_id = await self._ensure_conversation(req)

        # 持久化当前用户消息（在 graph 运行前，确保失败也不丢）
        if conversation_id is not None:
            dao = ConversationDAO(self.db)
            for m in reversed(req.messages):
                if m.role == "user":
                    # 简单去重：最后一条同内容 user 消息不重复写
                    last_user_content = m.content
                    # 查最近一条 user 消息是否同内容
                    existing = await dao.get_last_user_message(conversation_id)
                    if existing is None or existing != last_user_content:
                        await dao.add_message(conversation_id, "user", last_user_content, None)
                    break

        graph = build_graph(self.db, self.user_id)
        truncated = _truncate_messages([m.model_dump() for m in req.messages])
        initial = build_initial_messages(truncated)
        old_len = len(initial)

        inputs = {
            "messages": initial,
            "question_id": req.question_id,
            "user_id": self.user_id,
            "cards": [],
            "canvas": None,
        }

        if conversation_id is not None:
            yield _sse("conversation_id", {"id": conversation_id})

        final_messages: list[BaseMessage] = []
        final_cards: list[dict] = []
        sent_cards_ids: set[int] = set()  # 基于 id() 去重，防止重复 emit
        last_canvas: Optional[str] = None

        # 计时埋点
        llm_call_count = 0
        tool_timings: dict[str, float] = {}  # name -> start_time
        tool_durations: list[tuple[str, float]] = []  # (name, ms)
        first_token_ms: Optional[float] = None

        async for event in graph.astream_events(inputs, version="v2"):
            kind = event["event"]
            name = event.get("name", "")

            if kind == "on_chat_model_start":
                llm_call_count += 1
            elif kind == "on_chat_model_stream":
                chunk = event["data"].get("chunk")
                if chunk is None:
                    continue
                # reasoning（思考过程）：独立字段，实时透传
                add_kw = getattr(chunk, "additional_kwargs", None) or {}
                rc = add_kw.get("reasoning_content")
                if rc:
                    yield _sse("reasoning", {"text": rc})
                # 正文 token
                text = getattr(chunk, "content", "") or ""
                if text:
                    if first_token_ms is None:
                        first_token_ms = (time.monotonic() - t_start) * 1000
                    yield _sse("token", {"text": text})
            elif kind == "on_tool_start":
                tool_timings[name] = time.monotonic()
                yield _sse("tool_call_start", {
                    "name": name,
                    "args": event["data"].get("input"),
                })
            elif kind == "on_tool_end":
                if name in tool_timings:
                    tool_durations.append(
                        (name, (time.monotonic() - tool_timings.pop(name)) * 1000)
                    )
                output = event["data"].get("output")
                yield _sse("tool_call_end", {
                    "name": name,
                    "output": _to_jsonable(output),
                })
            elif kind == "on_chain_end":
                data = event.get("data") or {}
                out = data.get("output")
                node_name = name or event.get("name", "?")
                # 全量日志：记录每个 chain_end 的节点名和 output 结构
                if isinstance(out, dict):
                    logger.info("[stream.on_chain_end] node=%s keys=%s has_cards=%s cards_len=%s",
                                 node_name, list(out.keys()), "cards" in out,
                                 len(out.get("cards", [])) if isinstance(out.get("cards"), list) else None)
                else:
                    logger.info("[stream.on_chain_end] node=%s output_type=%s", node_name, type(out).__name__)
                if isinstance(out, dict):
                    if isinstance(out.get("messages"), list):
                        final_messages = out["messages"]
                    # 每次节点结束都扫描 cards，增量 emit
                    cards = out.get("cards")
                    if cards is not None:
                        logger.debug("[stream.on_chain_end] node=%s cards=%s", node_name, cards)
                    if isinstance(cards, list):
                        for card in cards:
                            cid = id(card)
                            if cid in sent_cards_ids:
                                logger.debug("[stream.card] SKIP duplicate id=%s type=%s qid=%s", cid, card.get("type"), card.get("question_id"))
                                continue
                            sent_cards_ids.add(cid)
                            final_cards.append(card)
                            logger.info("[stream.card] EMIT type=%s question_id=%s node=%s", card.get("type"), card.get("question_id"), node_name)
                            yield _sse("card", {"card": card})
                    # canvas 更新
                    canvas_val = out.get("canvas")
                    if isinstance(canvas_val, str) and canvas_val != last_canvas:
                        last_canvas = canvas_val
                        yield _sse("canvas", {"markdown": canvas_val})

        # ---------- 安全网：补发遗漏的 card ----------
        # on_chain_end 事件可能因 LangGraph 内部事件顺序问题遗漏 tools 节点的 card，
        # 这里从 final_messages 里的 tool_calls 重建，确保不丢。
        if final_messages:
            sent_qids = {c.get("question_id") for c in final_cards if c.get("type") == "question"}
            for m in final_messages:
                if isinstance(m, AIMessage) and m.tool_calls:
                    for tc in m.tool_calls:
                        if tc["name"] == "show_question_card":
                            qid = (tc.get("args") or {}).get("question_id")
                            if qid is not None and qid not in sent_qids:
                                logger.warning("[stream.safetynet] card MISSED during stream,补发 question_id=%s", qid)
                                # 从 final_messages 找 ToolMessage 里的详情
                                for tm in final_messages:
                                    if isinstance(tm, ToolMessage) and tm.name == "show_question_card":
                                        try:
                                            detail = json.loads(tm.content) if isinstance(tm.content, str) else tm.content
                                            if detail.get("question_id") == qid and detail.get("shown"):
                                                card = {
                                                    "type": "question",
                                                    "question_id": qid,
                                                    "is_real_exam": detail.get("is_real_exam", True),
                                                    "subject": detail.get("subject"),
                                                    "year": detail.get("year"),
                                                }
                                                final_cards.append(card)
                                                sent_qids.add(qid)
                                                yield _sse("card", {"card": card})
                                                break
                                        except (json.JSONDecodeError, AttributeError):
                                            pass
            # quiz / compare 同理
            sent_quiz_stems = {c.get("stem") for c in final_cards if c.get("type") == "quiz"}
            for m in final_messages:
                if isinstance(m, AIMessage) and m.tool_calls:
                    for tc in m.tool_calls:
                        if tc["name"] == "show_quiz_card":
                            stem = (tc.get("args") or {}).get("stem", "")
                            if stem and stem not in sent_quiz_stems:
                                logger.warning("[stream.safetynet] quiz card MISSED, 补发 stem=%s", stem[:30])
                                for tm in final_messages:
                                    if isinstance(tm, ToolMessage) and tm.name == "show_quiz_card":
                                        try:
                                            detail = json.loads(tm.content) if isinstance(tm.content, str) else tm.content
                                            if "mock" in str(detail) or "练习" in str(detail):
                                                args = tc.get("args") or {}
                                                opts_list = args.get("options") or []
                                                opts_dict: dict[str, str] = {}
                                                for i, opt in enumerate(opts_list[:4]):
                                                    letter = chr(ord("A") + i)
                                                    text = str(opt)
                                                    for prefix in (f"{letter}.", f"{letter}．", f"{letter}、", f"{letter}:"):
                                                        if text.startswith(prefix):
                                                            text = text[len(prefix):].strip()
                                                            break
                                                    opts_dict[letter] = text
                                                card = {
                                                    "type": "quiz",
                                                    "question_id": 0,
                                                    "is_real_exam": False,
                                                    "stem": stem,
                                                    "options": opts_dict,
                                                    "answer": str(args.get("answer", "A")).upper(),
                                                    "explain": args.get("explain", ""),
                                                    "subject": args.get("subject"),
                                                }
                                                final_cards.append(card)
                                                sent_quiz_stems.add(stem)
                                                yield _sse("card", {"card": card})
                                                break
                                        except (json.JSONDecodeError, AttributeError):
                                            pass

        logger.info("[stream] total cards emitted=%d (safetynet may have补发)", len(final_cards))

        # 持久化新增消息
        if conversation_id is not None and final_messages:
            try:
                await self._persist_new_messages(conversation_id, old_len, final_messages)
            except Exception as e:  # noqa: BLE001
                yield _sse("warn", {"msg": f"persist failed: {e}"})

        # 自动触发记忆整理（后台异步，不阻塞）
        if self.user_id is not None and final_messages:
            snapshot = copy.deepcopy(final_messages)
            async def _mem_job(uid: int = self.user_id, snap: list[BaseMessage] = snapshot) -> None:
                await run_memory_mode(uid, snap)
            await enqueue(self.user_id, _mem_job)

        # 抽积分
        reply = _final_reply(final_messages) if final_messages else ""
        awarded = await self._maybe_award_points(reply)
        if awarded > 0:
            yield _sse("points", {"delta": awarded, "reason": "AI 奖励"})
        await self.db.commit()

        # 计时汇总
        total_ms = (time.monotonic() - t_start) * 1000
        tool_summary = ", ".join(f"{n}={d:.0f}ms" for n, d in tool_durations) or "none"
        logger.info(
            "[agent.chat] total=%.0fms first_token=%s llm_calls=%d tools=[%s] tokens~%d user=%s conv=%s",
            total_ms,
            f"{first_token_ms:.0f}ms" if first_token_ms is not None else "n/a",
            llm_call_count,
            tool_summary,
            len(reply),
            self.user_id,
            conversation_id,
        )

        yield _sse("end", {"conversation_id": conversation_id})


# ---------- 辅助 ----------

def _derive_title(msgs) -> str:
    for m in msgs:
        if m.role == "user":
            return (m.content or "")[:40] or "新对话"
    return "新对话"


def _encode_message(m: BaseMessage) -> tuple[Optional[str], str, Optional[dict]]:
    """把 LangChain message 转成 DB 存储格式；SystemMessage 跳过（上下文注入产物）。

    deepseek-v4 思考模型：reasoning 在 additional_kwargs["reasoning_content"]，
    content 是纯正文。
    """
    if isinstance(m, SystemMessage):
        return None, "", None
    if isinstance(m, HumanMessage):
        return "user", str(m.content), None
    if isinstance(m, AIMessage):
        body = m.content if isinstance(m.content, str) else str(m.content)
        meta: dict = {}
        if m.tool_calls:
            meta["tool_calls"] = [
                {"id": tc["id"], "name": tc["name"], "args": tc.get("args") or {}}
                for tc in m.tool_calls
            ]
        reasoning = (m.additional_kwargs or {}).get("reasoning_content")
        if reasoning:
            meta["reasoning"] = reasoning
        return "assistant", body, (meta or None)
    if isinstance(m, ToolMessage):
        return "tool", str(m.content), {"tool_call_id": m.tool_call_id, "name": m.name}
    return None, "", None


def _sse(event: str, data: dict) -> str:
    payload = {"type": event, **data}
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _to_jsonable(obj):
    try:
        json.dumps(obj, ensure_ascii=False)
        return obj
    except (TypeError, ValueError):
        return str(obj)


def _extract_tool_calls(messages: list[BaseMessage]) -> list[ToolCall]:
    tool_results_by_id: dict[str, str] = {}
    for m in messages:
        if isinstance(m, ToolMessage):
            tool_results_by_id[m.tool_call_id] = (
                m.content if isinstance(m.content, str) else json.dumps(m.content, ensure_ascii=False)
            )
    out: list[ToolCall] = []
    for m in messages:
        if isinstance(m, AIMessage) and m.tool_calls:
            for tc in m.tool_calls:
                out.append(
                    ToolCall(
                        tool_name=tc["name"],
                        tool_args=tc["args"] or {},
                        result=tool_results_by_id.get(tc["id"]),
                    )
                )
    return out


def _final_reply(messages: list[BaseMessage]) -> str:
    for m in reversed(messages):
        if isinstance(m, AIMessage) and not m.tool_calls:
            return m.content if isinstance(m.content, str) else str(m.content)
    return ""
