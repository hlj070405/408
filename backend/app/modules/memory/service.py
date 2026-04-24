from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.memory.dao import MemoryDAO


class MemoryService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.dao = MemoryDAO(db)

    async def get_profile(self, user_id: int) -> str:
        row = await self.dao.get_or_create(user_id)
        return row.content

    async def save_profile(self, user_id: int, content: str) -> str:
        """分身写入档案。保留最大长度硬上限以防失控。"""
        # 信任 AI 自己压缩，但设置 3000 字硬上限兜底（字符，不是 token）
        if len(content) > 3000:
            content = content[:3000] + "\n...[截断]"
        row = await self.dao.update_content(user_id, content)
        return row.content
