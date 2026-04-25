"""主 Agent 的工具 schemas。

设计：这些 StructuredTool 只用来把 function schema 暴露给 LLM，
**真正的执行逻辑在 graph.py 的自定义 tools_node 里**（因为部分工具需要访问
graph state 里的完整 messages，标准 ToolNode 做不到）。
"""
from __future__ import annotations

from typing import Any, Optional

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field


class FetchRecordArgs(BaseModel):
    ref: str = Field(
        ...,
        description="引用标识。支持 'wrong:<answer_id>' 拉用户错题，'question:<qid>' 拉题目原文+官方答案。",
    )


class SimilarQuestionsArgs(BaseModel):
    query: str = Field(..., description="用于语义检索的自然语言查询")
    subject: Optional[str] = Field(None, description="可选科目过滤: ds/co/os/cn")
    top_k: int = Field(5, ge=1, le=20)


class DispatchMemoryArgs(BaseModel):
    """无参数：分身会拿到整段对话的完整副本，无需你总结。"""


class ShowQuestionCardArgs(BaseModel):
    question_id: int = Field(..., description="已有题目 id（DB 里 questions 表的主键）")


class ShowQuizCardArgs(BaseModel):
    """让前端渲染一道你现编的练习卡（不是 DB 里的真题）。"""
    stem: str = Field(..., description="题干（支持 Markdown/LaTeX）")
    options: list[str] = Field(
        ..., description='4 选项列表，每项形如 "A. ..." / "B. ..."',
    )
    answer: str = Field(..., description="正确答案字母，如 'A' 或 'AC'")
    explain: str = Field("", description="解析，用户答完后展示")
    subject: Optional[str] = Field(None, description="科目: ds/co/os/cn，可选")


class ShowCompareCardArgs(BaseModel):
    title: str
    columns: list[str] = Field(..., description="表头")
    rows: list[list[str]] = Field(..., description="每行单元格内容，长度需等于 columns")


class UpdateCanvasArgs(BaseModel):
    markdown: str = Field(
        ...,
        description="要展示在右侧白板上的 Markdown 内容。支持标题、列表、表格、代码块、LaTeX 公式。每次调用会替换整个白板。",
    )


async def _noop(*_: Any, **__: Any) -> str:
    # 占位；真正执行在自定义 tools_node
    return "impl_in_custom_node"


def build_main_tool_schemas() -> list[StructuredTool]:
    return [
        StructuredTool.from_function(
            coroutine=_noop,
            name="fetch_record",
            description=(
                "按引用拉取细节。常用于深挖用户档案里提到的具体记录，例如档案里写"
                "'TCP：薄弱 → see wrong:12'，你就可以调 fetch_record(ref='wrong:12') "
                "看当时的题目、用户答案、正确答案。"
            ),
            args_schema=FetchRecordArgs,
        ),
        StructuredTool.from_function(
            coroutine=_noop,
            name="search_similar_questions",
            description=(
                "在 2009-2025 408 真题库做语义检索。用户问'同类型题''历年考法'，"
                "或你想出一道同类练习检验用户时调用。"
            ),
            args_schema=SimilarQuestionsArgs,
        ),
        StructuredTool.from_function(
            coroutine=_noop,
            name="dispatch_memory",
            description=(
                "触发后台记忆整理。当你判断本轮对话里出现了值得长期记住的内容——"
                "用户的新进展、暴露的薄弱点、偏好/情绪/目标变化、或值得作为下次开场白"
                "的片段——就调用此工具。后台分身会拿到整段对话副本异步处理，"
                "你无需等待也无需关心结果，继续和用户对话即可。"
                "同一轮可多次调用；实在没什么值得记的时候别调。"
            ),
            args_schema=DispatchMemoryArgs,
        ),
        StructuredTool.from_function(
            coroutine=_noop,
            name="show_question_card",
            description=(
                "让前端渲染一道 DB 里的真题/已有题目为可交互卡片。"
                "用户可直接在卡片上作答并提交，正规进入答题/错题/掌握度记录链路。"
                "配合 search_similar_questions 获得 question_id 后使用。"
            ),
            args_schema=ShowQuestionCardArgs,
        ),
        StructuredTool.from_function(
            coroutine=_noop,
            name="show_quiz_card",
            description=(
                "你现编一道练习题展示给用户（不是 DB 里的真题）。"
                "系统会把它保存为 mock 题并分配 question_id，用户作答后同样进入错题本（会标记为非真题）。"
                "用于变体检验、强化某个具体知识点时用，比 Markdown 选项列表体验好得多。"
            ),
            args_schema=ShowQuizCardArgs,
        ),
        StructuredTool.from_function(
            coroutine=_noop,
            name="show_compare_card",
            description=(
                "展示一个对比表格（如：三次握手 vs 四次挥手、进程 vs 线程）。"
                "纯展示、无交互。比 Markdown 表格在手机上更清晰。"
            ),
            args_schema=ShowCompareCardArgs,
        ),
        StructuredTool.from_function(
            coroutine=_noop,
            name="update_canvas",
            description=(
                "更新右侧白板区的内容。白板是独立于对话的展示面板，适合放："
                "详细的知识梳理、步骤推导、对比表格、代码示例、公式推导等。"
                "你的对话回复保持简洁，把长篇结构化内容推到白板上。"
                "每次调用会替换整个白板，所以需要包含完整内容。"
                "使用 Markdown 格式（支持标题、列表、表格、代码块、LaTeX）。"
            ),
            args_schema=UpdateCanvasArgs,
        ),
    ]
