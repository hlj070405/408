from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class RAGQueryRequest(BaseModel):
    query: str
    subject: Optional[str] = None
    knowledge_point_id: Optional[int] = None
    top_k: int = 5
    include_video: bool = True
    include_notes: bool = True


class RAGChunkResult(BaseModel):
    chunk_id: int
    content: str
    score: float
    source_url: Optional[str]
    timestamp_start: Optional[int]
    timestamp_end: Optional[int]
    image_url: Optional[str]
    document_title: str
    source_type: str = "bilibili"
    knowledge_point_code: Optional[str] = None
    knowledge_point_name: Optional[str] = None

    model_config = {"from_attributes": True}


class RAGQueryResponse(BaseModel):
    results: list[RAGChunkResult]
    query: str
    total_found: int = 0


# ---- 知识文档导入 ----

class DocumentSource(str):
    EXAM_EXPLANATION = "exam_explanation"  # 真题解析
    USER_NOTE = "user_note"                # 用户笔记
    WIKI = "wiki"
    CUSTOM = "custom"


class ChunkCreateRequest(BaseModel):
    content: str
    knowledge_point_id: Optional[int] = None
    timestamp_start: Optional[int] = None
    timestamp_end: Optional[int] = None
    image_url: Optional[str] = None
    chunk_index: int = 0


class DocumentImportRequest(BaseModel):
    title: str
    subject: Optional[str] = None  # ds/co/os/cn
    source_type: str = "custom"  # exam_explanation / user_note / wiki / custom
    source_url: Optional[str] = None
    knowledge_point_id: Optional[int] = None
    chunks: list[ChunkCreateRequest] = Field(default_factory=list)


class DocumentImportResponse(BaseModel):
    document_id: int
    chunks_created: int
    message: str
