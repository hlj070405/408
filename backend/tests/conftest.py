"""pytest 共享配置。

- 将 backend/ 加入 sys.path，确保测试能直接 import app.*
- 自动设置 WindowsSelectorEventLoopPolicy，psycopg async 在 Windows 上要用
"""
import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
except Exception:
    pass
