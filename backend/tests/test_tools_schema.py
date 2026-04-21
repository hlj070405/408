"""tools.build_tools 输出的 LangChain 工具元数据结构。

锁定点：
- 名字和顺序（Agent 提示词和前端 UI 都依赖这些名字）
- 必填参数 schema
- 每个 tool 都绑定了 coroutine（async），否则 LangGraph ToolNode 在 ainvoke 时会退化
"""
from unittest.mock import MagicMock

from app.modules.agent.tools import (
    QuestionOfficialArgs,
    SimilarQuestionsArgs,
    UserNotesArgs,
    WrongHistoryArgs,
    build_tools,
)


EXPECTED_TOOL_NAMES = [
    "search_similar_questions",
    "search_user_notes",
    "get_question_official",
    "get_user_wrong_history",
]


def test_tool_names_and_order():
    tools = build_tools(db=MagicMock(), user_id=1)
    assert [t.name for t in tools] == EXPECTED_TOOL_NAMES


def test_all_tools_are_coroutines():
    tools = build_tools(db=MagicMock(), user_id=None)
    for t in tools:
        assert t.coroutine is not None, f"{t.name} 必须提供 async 实现给 LangGraph ToolNode"


def test_tool_args_schema_validates():
    # similar_questions
    args = SimilarQuestionsArgs(query="栈的出栈序列")
    assert args.top_k == 5 and args.subject is None

    # top_k 越界保护
    import pytest
    with pytest.raises(Exception):
        SimilarQuestionsArgs(query="x", top_k=999)

    # question_official 必须传 question_id
    assert QuestionOfficialArgs(question_id=1).question_id == 1
    with pytest.raises(Exception):
        QuestionOfficialArgs()

    # user notes 默认
    assert UserNotesArgs(query="笔记").top_k == 5

    # wrong history 默认
    assert WrongHistoryArgs().limit == 10


def test_tool_descriptions_non_empty_and_mention_anchor():
    """get_question_official 的描述必须提"锚点/官方答案"类词，确保 LLM 知道怎么用它做答案锚定。"""
    tools = build_tools(db=MagicMock(), user_id=1)
    by_name = {t.name: t for t in tools}
    assert all(t.description and len(t.description) > 10 for t in tools)
    anchor_desc = by_name["get_question_official"].description
    assert "锚" in anchor_desc or "官方答案" in anchor_desc
