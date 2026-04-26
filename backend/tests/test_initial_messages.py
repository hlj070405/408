"""API 层传入的 [{role,content}] 转 LangChain BaseMessage 列表。

被测：`app.modules.agent.graph.build_initial_messages`
锁定点：SYSTEM_PROMPT 必定在首条；role 映射不遗漏；未知 role 被丢弃。
"""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.modules.agent.graph import SYSTEM_PROMPT_BASE, build_initial_messages


def test_prepends_system_prompt():
    msgs = build_initial_messages([{"role": "user", "content": "hi"}])
    assert isinstance(msgs[0], SystemMessage)
    assert msgs[0].content == SYSTEM_PROMPT_BASE


def test_role_mapping():
    msgs = build_initial_messages([
        {"role": "user", "content": "Q1"},
        {"role": "assistant", "content": "A1"},
        {"role": "user", "content": "Q2"},
    ])
    # 第 0 条是 SYSTEM_PROMPT
    assert isinstance(msgs[1], HumanMessage) and msgs[1].content == "Q1"
    assert isinstance(msgs[2], AIMessage) and msgs[2].content == "A1"
    assert isinstance(msgs[3], HumanMessage) and msgs[3].content == "Q2"
    assert len(msgs) == 4


def test_system_from_api_layer_preserved():
    msgs = build_initial_messages([
        {"role": "system", "content": "额外系统信息"},
        {"role": "user", "content": "hi"},
    ])
    # 首条仍是 SYSTEM_PROMPT；第二条是用户传的 system
    assert msgs[0].content == SYSTEM_PROMPT_BASE
    assert isinstance(msgs[1], SystemMessage) and msgs[1].content == "额外系统信息"


def test_unknown_role_dropped():
    msgs = build_initial_messages([
        {"role": "tool", "content": "忽略"},
        {"role": "user", "content": "real"},
    ])
    # 首条 SYSTEM_PROMPT + 仅 HumanMessage
    assert len(msgs) == 2
    assert isinstance(msgs[1], HumanMessage)
