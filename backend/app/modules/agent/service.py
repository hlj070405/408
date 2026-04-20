import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.http import get_http_client
from app.modules.agent.schemas import AgentChatRequest, AgentChatResponse, ChatMessage
from app.modules.rag.service import RAGService
from app.modules.rag.schemas import RAGQueryRequest

settings = get_settings()

SYSTEM_PROMPT = """你是星星作废（Star Void）的 AI 助教，专门辅导计算机考研 408（数据结构、计算机组成原理、操作系统、计算机网络）。
你的回答应该：
1. 紧扣 408 考纲，以历年真题为锚点
2. 优先给出解题思路和方法论，而不是直接给答案
3. 用通俗易懂的方式解释概念，可以举生活中的例子
4. 如果涉及算法，给出时间/空间复杂度分析
5. 指出该知识点在历年真题中的考频和常见考法

当题目上下文提供了标准答案时，以标准答案为准进行讲解，不要臆造。
当你收到 RAG 检索的上下文信息时，优先基于这些上下文回答。"""


class AgentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.rag_service = RAGService(db)

    async def chat(self, req: AgentChatRequest) -> AgentChatResponse:
        rag_results = []

        # 从最近一条用户消息提取 query 做 RAG 召回
        user_query = ""
        for msg in reversed(req.messages):
            if msg.role == "user":
                user_query = msg.content
                break

        if user_query:
            rag_req = RAGQueryRequest(
                query=user_query,
                knowledge_point_id=req.knowledge_point_id,
                top_k=5,
            )
            try:
                rag_resp = await self.rag_service.query(rag_req)
                rag_results = [r.model_dump() for r in rag_resp.results]
            except Exception:
                pass  # RAG 失败不阻塞对话

        # 构建带 RAG 上下文的消息列表
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        if rag_results:
            context_parts = []
            for r in rag_results:
                part = f"[来源: {r['document_title']}]"
                if r.get("source_url") and r.get("timestamp_start") is not None:
                    part += f" (视频 {r['timestamp_start']}s-{r['timestamp_end']}s)"
                part += f"\n{r['content']}"
                context_parts.append(part)
            context_text = "\n---\n".join(context_parts)
            messages.append({
                "role": "system",
                "content": f"以下是与用户问题相关的知识库内容，请基于这些内容回答：\n\n{context_text}",
            })

        for msg in req.messages:
            messages.append({"role": msg.role, "content": msg.content})

        # 调用硅基流动 Chat API（复用连接池）
        reply = await self._call_llm(messages)

        return AgentChatResponse(
            reply=reply,
            rag_results=rag_results,
        )

    async def _call_llm(self, messages: list[dict]) -> str:
        client = get_http_client()
        resp = await client.post(
            f"{settings.SILICONFLOW_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {settings.SILICONFLOW_API_KEY}"},
            json={
                "model": settings.SILICONFLOW_CHAT_MODEL,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 2048,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
