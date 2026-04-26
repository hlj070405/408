"""_truncate_messages 单元测试：验证按轮次截断逻辑。

覆盖：
- 短对话不截断
- 长对话保留最近 N 轮
- 无 user 消息时不截断
- 全是 user 消息的边界
- 自定义 max_rounds
"""
import pytest

from app.modules.agent.service import _truncate_messages


def _make_messages(n_rounds: int) -> list[dict]:
    """构造 n_rounds 轮对话（每轮 1 user + 1 assistant）。"""
    msgs = []
    for i in range(n_rounds):
        msgs.append({"role": "user", "content": f"Q{i+1}"})
        msgs.append({"role": "assistant", "content": f"A{i+1}"})
    return msgs


def test_short_conversation_not_truncated():
    """6 轮（12 条）≤ 6*3=18，不截断。"""
    msgs = _make_messages(6)
    result = _truncate_messages(msgs)
    assert result is msgs  # 原样返回


def test_short_conversation_below_threshold():
    """3 轮（6 条）远低于阈值，不截断。"""
    msgs = _make_messages(3)
    result = _truncate_messages(msgs)
    assert len(result) == 6


def test_long_conversation_truncates_to_last_n_rounds():
    """10 轮对话，默认 max_rounds=6，应保留最近 6 轮。"""
    msgs = _make_messages(10)
    result = _truncate_messages(msgs, max_rounds=6)
    # 最近 6 轮 = 12 条消息（6 user + 6 assistant）
    assert len(result) == 12
    # 第一条保留的应是 Q5（第5轮的 user）
    assert result[0]["content"] == "Q5"
    # 最后一条是 A10
    assert result[-1]["content"] == "A10"


def test_custom_max_rounds():
    """max_rounds=3 保留最近 3 轮。"""
    msgs = _make_messages(7)
    result = _truncate_messages(msgs, max_rounds=3)
    assert len(result) == 6  # 3 轮 × 2 条
    assert result[0]["content"] == "Q5"
    assert result[-1]["content"] == "A7"


def test_messages_with_tool_calls():
    """带 tool_calls 的多轮：1 user + 1 assistant(tool_calls) + 1 tool + 1 assistant(final)。
    截断应按 user 消息数计算轮次。
    """
    msgs = []
    for i in range(8):
        msgs.append({"role": "user", "content": f"Q{i+1}"})
        msgs.append({"role": "assistant", "content": "", "tool_calls": [{"name": "search", "args": {"query": "x"}}]})
        msgs.append({"role": "tool", "content": "result"})
        msgs.append({"role": "assistant", "content": f"A{i+1}"})
    # 8 轮，每轮 4 条 = 32 条
    result = _truncate_messages(msgs, max_rounds=4)
    # 保留最近 4 轮 = 16 条
    assert len(result) == 16
    # 第一条是 Q5
    assert result[0]["content"] == "Q5"


def test_no_user_messages_not_truncated():
    """只有 assistant 消息，无 user 消息，不应截断（cutoff=0）。"""
    msgs = [
        {"role": "assistant", "content": "A1"},
        {"role": "assistant", "content": "A2"},
        {"role": "assistant", "content": "A3"},
    ] * 5  # 15 条
    result = _truncate_messages(msgs, max_rounds=2)
    # 无 user 消息 → user_count 永远 0 → cutoff=0 → 原样返回
    assert len(result) == len(msgs)


def test_single_round_long_content():
    """1 轮但条目很多（含 tool 交互），不应截断。"""
    msgs = [
        {"role": "user", "content": "Q1"},
        {"role": "assistant", "content": "", "tool_calls": []},
        {"role": "tool", "content": "r1"},
        {"role": "assistant", "content": "", "tool_calls": []},
        {"role": "tool", "content": "r2"},
        {"role": "assistant", "content": "A1"},
    ]
    result = _truncate_messages(msgs, max_rounds=6)
    assert len(result) == 6


def test_exactly_at_boundary():
    """恰好 max_rounds 轮，cutoff 应为 0（不截断）。"""
    msgs = _make_messages(6)
    # 12 条 > 6*3=18? 不，12 < 18，走快速返回
    result = _truncate_messages(msgs, max_rounds=6)
    assert result is msgs


def test_truncate_preserves_order():
    """截断后消息顺序不变。"""
    msgs = _make_messages(10)
    result = _truncate_messages(msgs, max_rounds=3)
    # 验证 user/assistant 交替
    for i in range(0, len(result), 2):
        assert result[i]["role"] == "user"
        assert result[i + 1]["role"] == "assistant"
