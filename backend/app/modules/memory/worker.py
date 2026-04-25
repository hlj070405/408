"""记忆模式分身（极简版）。

设计简化：
- 不用 LangGraph、不用工具调用、不用多轮 reasoning
- 单次 LLM 调用：把"当前档案 + 对话转录"塞进 prompt，让模型直接输出新版档案
- 模型若判断无需更新，输出 `<no_change>`

收益（相比上一版工具循环）：
- 7.4s → ~2.5s
- 4 次 LLM 调用 → 1 次
- 6.3K tokens → ~3K tokens

注意：`_fetch_record_impl` 仍被主 Agent 的 `agent/graph.py` 导入复用，这里保留。
"""
from __future__ import annotations

import logging
from typing import Any

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_deepseek import ChatDeepSeek
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import async_session
from app.modules.memory.service import MemoryService
from app.modules.quiz.models import Question, UserAnswer
from app.modules.rag.models import DOC_TYPE_MASTERY_NOTE
from app.modules.rag.schemas import ChunkCreateRequest, DocumentImportRequest
from app.modules.rag.service import RAGService
from app.modules.track.models import UserQuestionNote

logger = logging.getLogger(__name__)
settings = get_settings()


MEMORY_SYSTEM_PROMPT = """# 角色：记忆整理官

你的唯一任务：阅读「当前用户档案」和「最近对话转录」，输出**新版档案全文**（覆盖式写入）。

## 判断逻辑
**重点看最后一轮对话**。若最后一轮出现以下任一情况，则更新档案：
- 用户暴露了新的薄弱点 / 确认掌握了某块
- 情绪、状态、节奏明显变化
- 新的偏好 / 学习目标 / 时间表调整
- 值得作为下次见面切入点的话题
若最后一轮只是寒暄、简单确认、无实质新信息，**仅输出**这一行：`<no_change>`
不要为了"做点什么"而修改档案；旧档案中仍有效的内容必须原样保留。

## 输出格式（重要）
- **直接输出新档案纯文本**，不要任何解释、前缀、Markdown 代码块包裹
- 中文，自由格式（建议用 `## 子标题` + 列表）
- **保持 1000 字以内**
- 板块可自拟，参考：基本信息 / 当前薄弱点 / 已掌握 / 偏好与状态 / 下次开场白
- 引用新增薄弱点时带来源标记，如 `B+ 树插入：薄弱 → 2023#25 卡住`

## 关于「下次开场白」
**这一段会被下一次会话的助教直接说给用户听**，请按以下要求写：
- 助教第一人称、中文口语，像真人开场，不超过 1-2 句
- 自然衔接上次状态，让用户感到"被记住"，避免生硬复述
- 例：`今晚先把流水线冒险梳理一下吗？上次你说三类冒险完全没思路。`
- ❌ 不要写成第三人称备忘（错误：`先问流水线进展，再确认 B+ 树`）

## 原则
- **覆盖写**：不要丢掉旧档案中仍有效的内容；同时删减已不重要的旧条目
- **精而不冗**：能用一句话别用两句
- **档案的其他部分**（不含开场白）是给下一次的助教看的客观备忘，不要写成对话语气
"""


# ---------- 仍被主 Agent 复用的工具实现 ----------

async def _fetch_record_impl(db: AsyncSession, user_id: int, ref: str) -> dict:
    """主 Agent 的 fetch_record 工具实现。保留在此文件以避免大改 import。"""
    try:
        kind, raw_id = ref.split(":", 1)
        rid = int(raw_id)
    except (ValueError, AttributeError):
        return {"error": f"引用格式错误: {ref}，应为 'wrong:12' 或 'question:88'"}

    async def _get_latest_note(question_id: int) -> Optional[str]:
        """辅助：取用户对某题的最新掌握摘要"""
        note_row = (
            await db.execute(
                select(UserQuestionNote)
                .where(
                    UserQuestionNote.user_id == user_id,
                    UserQuestionNote.question_id == question_id,
                )
                .order_by(UserQuestionNote.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        return note_row.note if note_row else None

    if kind == "wrong":
        row = (
            await db.execute(
                select(UserAnswer).where(
                    UserAnswer.id == rid, UserAnswer.user_id == user_id
                )
            )
        ).scalar_one_or_none()
        if not row:
            return {"error": f"错题记录 {rid} 不存在或无权访问"}
        q = (
            await db.execute(select(Question).where(Question.id == row.question_id))
        ).scalar_one_or_none()
        result = {
            "answer_id": row.id,
            "question_id": row.question_id,
            "user_answer": row.user_answer,
            "correct_answer": q.answer if q else None,
            "is_correct": row.is_correct,
            "question_content": (q.content if q else "")[:300],
            "answered_at": row.created_at.isoformat() if row.created_at else None,
        }
        note = await _get_latest_note(row.question_id)
        if note:
            result["mastery_note"] = note
        return result

    if kind == "question":
        q = (
            await db.execute(select(Question).where(Question.id == rid))
        ).scalar_one_or_none()
        if not q:
            return {"error": f"题目 {rid} 不存在"}
        result = {
            "question_id": q.id,
            "year": q.year,
            "subject": q.subject.value if q.subject else None,
            "content": q.content,
            "answer": q.answer,
            "explanation": (q.explanation or "")[:300],
        }
        note = await _get_latest_note(rid)
        if note:
            result["mastery_note"] = note
        return result

    return {"error": f"未知引用类型: {kind}"}


# ---------- LLM ----------

def _make_llm() -> ChatDeepSeek:
    """记忆分身走 Flash 模型。无工具绑定，纯文本生成。

    使用 ChatDeepSeek 而非 ChatOpenAI：原生把 OpenAI 兼容协议的 delta.reasoning_content
    抽到 additional_kwargs["reasoning_content"]，msg.content 仅含真实回答，无需手动剥离。
    详见主 Agent 同样选择：app/modules/agent/graph.py。

    enable_thinking=True 让 flash 在归纳档案前先想一想，质量更高；后台异步不影响用户。
    """
    from app.core.http import make_no_proxy_async_client, make_no_proxy_sync_client
    return ChatDeepSeek(
        model=settings.DASHSCOPE_MEMORY_MODEL,
        api_key=settings.DASHSCOPE_API_KEY,
        api_base=settings.DASHSCOPE_BASE_URL,
        temperature=0.3,
        timeout=120,
        http_client=make_no_proxy_sync_client(120),
        http_async_client=make_no_proxy_async_client(120),
        # max_tokens 走 extra_body：langchain 顶层 max_tokens 会被改成
        # max_completion_tokens，DashScope 兼容端点不认。
        extra_body={"enable_thinking": True, "max_tokens": 1500},
    )


# ---------- 转录渲染 ----------

def _render_transcript(snapshot: list[BaseMessage]) -> str:
    """把主 Agent 的消息历史压成纯文本转录，剥离原 system prompt 与工具细节，
    避免 worker 把它当成自己的角色指令。"""
    lines: list[str] = []
    for m in snapshot:
        if isinstance(m, SystemMessage):
            continue
        if isinstance(m, HumanMessage):
            role = "用户"
            content = str(m.content or "").strip()
        elif isinstance(m, AIMessage):
            role = "助教"
            content = str(m.content or "").strip()
            if not content and getattr(m, "tool_calls", None):
                names = ", ".join(tc.get("name", "?") for tc in m.tool_calls)
                content = f"[调用工具: {names}]"
        elif isinstance(m, ToolMessage):
            role = "工具结果"
            content = str(m.content or "").strip()
            if len(content) > 2000:
                content = content[:2000] + "…(已截断)"
        else:
            continue
        if not content:
            continue
        lines.append(f"{role}: {content}")
    return "\n\n".join(lines) if lines else "（对话为空）"


# ---------- 输出清洗 ----------

NO_CHANGE_TOKEN = "<no_change>"


def _strip_code_fence(text: str) -> str:
    """模型偶尔会用 ``` 包裹，剥掉。"""
    t = text.strip()
    if t.startswith("```"):
        # 去掉首行 ``` 或 ```markdown
        first_newline = t.find("\n")
        if first_newline != -1:
            t = t[first_newline + 1:]
        # 去掉结尾 ```
        if t.rstrip().endswith("```"):
            t = t.rstrip()[:-3]
    return t.strip()


# ---------- 对外入口 ----------

async def run_memory_mode(
    user_id: int, snapshot_messages: list[BaseMessage]
) -> None:
    """单次 LLM 调用整理记忆。本函数异常不外抛：单次失败只打 log。"""
    try:
        transcript = _render_transcript(snapshot_messages)

        # 1. 预读当前档案，注入 prompt
        async with async_session() as db:
            current_profile = await MemoryService(db).get_profile(user_id)

        system = SystemMessage(
            content=(
                MEMORY_SYSTEM_PROMPT
                + "\n\n## 当前档案\n"
                + (current_profile or "（空白）")
            )
        )
        human = HumanMessage(
            content=(
                "## 最近对话转录\n\n"
                "===== 转录开始 =====\n"
                f"{transcript}\n"
                "===== 转录结束 ====="
            )
        )

        # 2. 单次 LLM 调用
        llm = _make_llm()
        resp = await llm.ainvoke([system, human])
        raw = (resp.content if isinstance(resp.content, str) else "").strip()

        # 3. 解析输出
        # enable_thinking=False 已确保 content 不含 reasoning。
        if not raw:
            logger.info("记忆模式：模型输出为空，跳过 user_id=%s", user_id)
            return

        if NO_CHANGE_TOKEN in raw:
            logger.info("记忆模式：模型判定无更新 user_id=%s", user_id)
            return

        new_content = _strip_code_fence(raw)
        if not new_content or NO_CHANGE_TOKEN in new_content:
            logger.info("记忆模式：清洗后为空/no_change，跳过 user_id=%s", user_id)
            return

        # 4. 落库
        async with async_session() as db:
            saved = await MemoryService(db).save_profile(user_id, new_content)
        logger.info(
            "记忆模式完成 user_id=%s 新档案 %d 字", user_id, len(saved)
        )
    except Exception:  # noqa: BLE001
        logger.exception("记忆模式失败 user_id=%s", user_id)


# ---------- 题目掌握摘要 ----------

QUESTION_NOTE_PROMPT = """# 角色：题目掌握摘要官

你的任务：根据用户对该题的答题历史和旧摘要，输出**新版掌握摘要**（1-3 句话）。

## 输入
- 旧摘要（可能为空）
- 答题历史（每次：对/错、用户答案、正确答案、耗时）

## 输出要求
- 1-3 句话，描述用户对该题的掌握情况
- 包含：做对了几次/共几次、典型错误模式（如"总选B但正确是C"）、是否已掌握
- 若已完全掌握（连续答对），简要说明即可
- 直接输出纯文本，不要代码块、不要前缀

## 示例
- 做了2次全错，都选了B（正确C），混淆了B+树分裂和合并的判断条件，尚未掌握
- 第1次错选AD（正确ACD），漏选了C选项（进程同步需要互斥），第2次答对，已掌握
- 已掌握（2/2全对）"""


async def update_question_note(user_id: int, question_id: int) -> None:
    """拉取旧摘要 + 答题历史 → LLM 生成新摘要 → 落库 + RAG embedding。

    异常不外抛，单次失败只打 log。
    """
    try:
        async with async_session() as db:
            # 1. 拉题目信息
            q = (await db.execute(
                select(Question).where(Question.id == question_id)
            )).scalar_one_or_none()
            if not q:
                logger.warning("题目掌握摘要：题目 %s 不存在", question_id)
                return

            # 2. 拉答题历史
            answers = (await db.execute(
                select(UserAnswer)
                .where(UserAnswer.user_id == user_id, UserAnswer.question_id == question_id)
                .order_by(UserAnswer.created_at)
            )).scalars().all()

            if not answers:
                return  # 没答过，不生成

            # 3. 拉旧摘要（取最新一条）
            old_note_row = (await db.execute(
                select(UserQuestionNote)
                .where(
                    UserQuestionNote.user_id == user_id,
                    UserQuestionNote.question_id == question_id,
                )
                .order_by(UserQuestionNote.created_at.desc())
                .limit(1)
            )).scalar_one_or_none()
            old_note = old_note_row.note if old_note_row else None

        # 4. 构造 LLM 输入
        answer_lines = []
        for i, a in enumerate(answers, 1):
            status = "✓" if a.is_correct else "✗"
            time_info = f", 耗时{a.time_spent_sec}s" if a.time_spent_sec else ""
            answer_lines.append(
                f"第{i}次: {status} | 用户答案={a.user_answer} | 正确答案={q.answer}{time_info}"
            )
        history_text = "\n".join(answer_lines)

        system = SystemMessage(content=QUESTION_NOTE_PROMPT)
        human_parts = [
            f"## 题目\n{q.subject.value} {q.year}年#{q.number} ({q.question_type.value})",
            f"## 答题历史\n{history_text}",
        ]
        if old_note:
            human_parts.append(f"## 旧摘要\n{old_note}")
        human = HumanMessage(content="\n\n".join(human_parts))

        # 5. LLM 调用
        llm = _make_llm()
        resp = await llm.ainvoke([system, human])
        raw = (resp.content if isinstance(resp.content, str) else "").strip()
        if not raw:
            logger.info("题目掌握摘要：模型输出为空，跳过 qid=%s uid=%s", question_id, user_id)
            return

        new_note = _strip_code_fence(raw)

        # 6. 落库（append-only）
        async with async_session() as db:
            note_row = UserQuestionNote(
                user_id=user_id,
                question_id=question_id,
                note=new_note,
            )
            db.add(note_row)
            await db.commit()

        # 7. 写入 RAG（embedding）
        async with async_session() as db:
            rag = RAGService(db)
            await rag.import_document(DocumentImportRequest(
                title=f"掌握摘要: {q.subject.value} {q.year}年#{q.number}",
                subject=q.subject.value,
                doc_type=DOC_TYPE_MASTERY_NOTE,
                source_type="auto_mastery",
                owner_user_id=user_id,
                knowledge_point_id=q.knowledge_point_id,
                doc_metadata={"question_id": question_id, "year": q.year, "number": q.number},
                chunks=[ChunkCreateRequest(
                    content=new_note,
                    chunk_index=0,
                    chunk_metadata={
                        "question_id": question_id,
                        "subject": q.subject.value,
                        "year": q.year,
                        "number": q.number,
                    },
                )],
            ))

        logger.info(
            "题目掌握摘要完成 uid=%s qid=%s note=%d字",
            user_id, question_id, len(new_note),
        )
    except Exception:  # noqa: BLE001
        logger.exception("题目掌握摘要失败 uid=%s qid=%s", user_id, question_id)
