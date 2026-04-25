"""backend/app/core/http.py
全局共享的 httpx.AsyncClient，复用连接池。
在 lifespan 中管理生命周期。

强制 trust_env=False：本项目的所有外部 API（DashScope 等）都在国内，
绕过系统代理（梯子），避免走代理后产生大延迟/抖动。
"""
import httpx
from contextlib import asynccontextmanager

# 全局：禁止 httpx 自动读取 HTTP_PROXY/HTTPS_PROXY/ALL_PROXY 等环境变量
NO_PROXY_TRUST_ENV = False

_http_client: httpx.AsyncClient | None = None


def get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None:
        _http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(60.0),
            limits=httpx.Limits(
                max_keepalive_connections=20,
                max_connections=100,
            ),
            trust_env=NO_PROXY_TRUST_ENV,
        )
    return _http_client


def make_no_proxy_async_client(timeout: float = 120.0) -> httpx.AsyncClient:
    """供 OpenAI SDK / LangChain ChatOpenAI 使用的不走代理的异步客户端。"""
    return httpx.AsyncClient(
        timeout=httpx.Timeout(timeout),
        trust_env=NO_PROXY_TRUST_ENV,
    )


def make_no_proxy_sync_client(timeout: float = 120.0) -> httpx.Client:
    """供 OpenAI SDK / LangChain ChatOpenAI 使用的不走代理的同步客户端。"""
    return httpx.Client(
        timeout=httpx.Timeout(timeout),
        trust_env=NO_PROXY_TRUST_ENV,
    )


async def close_http_client():
    global _http_client
    if _http_client is not None:
        await _http_client.aclose()
        _http_client = None


@asynccontextmanager
async def http_lifespan():
    yield
    await close_http_client()
