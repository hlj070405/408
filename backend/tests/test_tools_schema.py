"""tools.build_tools 输出的 LangChain 工具元数据结构。

锁定点：
- 名字和顺序（Agent 提示词和前端 UI 都依赖这些名字）
- 必填参数 schema
- 每个 tool 都绑定了 coroutine（async），否则 LangGraph ToolNode 在 ainvoke 时会退化
"""
from unittest.mock import MagicMock

from app.modules.agent.tools import (
    FetchRecordArgs,
    SimilarQuestionsArgs,
    ShowQuestionCardArgs,
    ShowQuizCardArgs,
    build_main_tool_schemas,
)


EXPECTED_TOOL_NAMES = [
    "fetch_record",
    "search_similar_questions",
    "show_question_card",
    "show_quiz_card",
    "show_compare_card",
    "update_canvas",
]


def test_tool_names_and_order():
    tools = build_main_tool_schemas()
    assert [t.name for t in tools] == EXPECTED_TOOL_NAMES


def test_all_tools_are_coroutines():
    tools = build_main_tool_schemas()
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

    # fetch_record 必须传 ref
    assert FetchRecordArgs(ref="wrong:12").ref == "wrong:12"
    with pytest.raises(Exception):
        FetchRecordArgs()

    # show_question_card 必须传 question_id
    assert ShowQuestionCardArgs(question_id=1).question_id == 1

    # show_quiz_card 必填字段
    quiz = ShowQuizCardArgs(
        stem="题干",
        options=["A. 1", "B. 2", "C. 3", "D. 4"],
        answer="A",
    )
    assert quiz.explain == ""  # 默认空


def test_tool_descriptions_non_empty_and_mention_anchor():
    """show_question_card 的描述必须提"锚点/官方答案"类词，确保 LLM 知道怎么用它做答案锚定。"""
    tools = build_main_tool_schemas()
    by_name = {t.name: t for t in tools}
    assert all(t.description and len(t.description) > 10 for t in tools)
    anchor_desc = by_name["show_question_card"].description
    assert "锚" in anchor_desc or "官方答案" in anchor_desc or "答案" in anchor_desc
