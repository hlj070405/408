"""_get_main_llm 单例测试：验证 LLM 实例缓存复用。

覆盖：
- 首次调用创建实例
- 后续调用返回同一实例
- monkeypatch 重置后创建新实例
"""
import pytest

import app.modules.agent.graph as graph_mod


def test_get_main_llm_returns_same_instance(monkeypatch):
    """连续调用 _get_main_llm 返回同一对象。"""
    # 重置单例
    monkeypatch.setattr(graph_mod, "_main_llm", None)

    # 用 mock 替代真实 LLM 构造（避免真实 API key 调用）
    from unittest.mock import MagicMock
    mock_llm = MagicMock()
    call_count = 0

    def fake_llm_ctor(**kwargs):
        nonlocal call_count
        call_count += 1
        return mock_llm

    monkeypatch.setattr(graph_mod, "ChatDeepSeek", fake_llm_ctor)

    llm1 = graph_mod._get_main_llm()
    llm2 = graph_mod._get_main_llm()

    assert llm1 is llm2
    assert call_count == 1  # 只构造一次


def test_get_main_llm_creates_new_after_reset(monkeypatch):
    """重置 _main_llm 后再次调用会创建新实例。"""
    from unittest.mock import MagicMock

    instances = []

    def fake_llm_ctor(**kwargs):
        m = MagicMock()
        instances.append(m)
        return m

    monkeypatch.setattr(graph_mod, "ChatDeepSeek", fake_llm_ctor)

    # 首次
    monkeypatch.setattr(graph_mod, "_main_llm", None)
    llm1 = graph_mod._get_main_llm()

    # 重置
    monkeypatch.setattr(graph_mod, "_main_llm", None)
    llm2 = graph_mod._get_main_llm()

    assert llm1 is not llm2
    assert len(instances) == 2


def test_get_main_llm_existing_instance_returned_directly(monkeypatch):
    """如果 _main_llm 已有值，直接返回不调用 ChatDeepSeek。"""
    from unittest.mock import MagicMock

    existing = MagicMock()
    monkeypatch.setattr(graph_mod, "_main_llm", existing)

    # ChatDeepSeek 不应被调用，如果被调用则抛异常
    def _should_not_call(**kwargs):
        raise AssertionError("ChatDeepSeek 不应被调用")

    monkeypatch.setattr(graph_mod, "ChatDeepSeek", _should_not_call)

    result = graph_mod._get_main_llm()
    assert result is existing
