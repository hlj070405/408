"""backend/app/core/http.py
全局共享的 httpx.AsyncClient，复用连接池。
在 lifespan 中管理生命周期。
"""
import httpx
from contextlib import asynccontextmanager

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
        )
    return _http_client


async def close_http_client():
    global _http_client
    if _http_client is not None:
        await _http_client.aclose()
        _http_client = None


@asynccontextmanager
async def http_lifespan():
    yield
    await close_http_client()
