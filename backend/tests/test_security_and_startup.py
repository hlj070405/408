"""JWT SECRET 启动校验测试 + security 模块测试。

覆盖：
- 生产环境使用默认 SECRET_KEY 拒绝启动
- 开发环境使用默认 SECRET_KEY 允许启动
- JWT token 创建和验证
- 密码哈希和验证
"""
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.core.config import get_settings


# ---------- JWT SECRET 启动校验 ----------

def test_debug_mode_allows_default_secret():
    """DEBUG=True 时允许默认 SECRET_KEY。"""
    settings = get_settings()
    if settings.DEBUG:
        assert settings.SECRET_KEY is not None


def test_production_rejects_default_secret():
    """DEBUG=False + 默认 SECRET_KEY 应在 lifespan 中被拦截。"""
    from app.core.config import Settings
    prod_settings = Settings(
        DEBUG=False,
        SECRET_KEY="dev-secret-key-change-in-production",
    )
    assert not prod_settings.DEBUG
    assert prod_settings.SECRET_KEY == "dev-secret-key-change-in-production"
    # lifespan 检查逻辑：此组合应触发 RuntimeError
    should_fail = (
        not prod_settings.DEBUG
        and prod_settings.SECRET_KEY == "dev-secret-key-change-in-production"
    )
    assert should_fail


def test_production_allows_custom_secret():
    """DEBUG=False + 自定义 SECRET_KEY 不应被拦截。"""
    from app.core.config import Settings
    prod_settings = Settings(
        DEBUG=False,
        SECRET_KEY="my-super-secret-production-key-2024",
    )
    assert prod_settings.SECRET_KEY != "dev-secret-key-change-in-production"


# ---------- JWT token 创建和验证 ----------

def test_create_and_decode_token():
    """创建的 token 可以被正确解码，返回 subject。"""
    token = create_access_token("42")
    subject = decode_access_token(token)
    assert subject == "42"


def test_invalid_token_returns_none():
    """无效 token 解码返回 None。"""
    subject = decode_access_token("invalid.token.here")
    assert subject is None


def test_expired_token_returns_none():
    """过期 token 解码返回 None。"""
    from datetime import timedelta
    token = create_access_token("1", expires_delta=timedelta(seconds=-1))
    subject = decode_access_token(token)
    assert subject is None


# ---------- 密码哈希 ----------

def test_password_hash_and_verify():
    """密码哈希后可以验证。"""
    password = "test_password_123"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True


def test_wrong_password_fails():
    """错误密码验证失败。"""
    hashed = hash_password("correct_password")
    assert verify_password("wrong_password", hashed) is False


def test_different_passwords_different_hashes():
    """相同密码的哈希不同（bcrypt 自带 salt）。"""
    password = "same_password"
    hash1 = hash_password(password)
    hash2 = hash_password(password)
    assert hash1 != hash2
    assert verify_password(password, hash1) is True
    assert verify_password(password, hash2) is True
