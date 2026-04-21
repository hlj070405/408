from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class RAGQueryRequest(BaseModel):
    query: str
    subject: Optional[str] = None
    knowledge_point_id: Optional[int] = None
    doc_type: Optional[str] = None           # real_exam_question / user_note / wiki
    owner_user_id: Optional[int] = None      # 传入当前用户则搜其私有 + 公共
    include_public: bool = True
    top_k: int = 5


class RAGChunkResult(BaseModel):
    chunk_id: int
    document_id: int
    content: str
    score: float
    source_url: Optional[str] = None
    timestamp_start: Optional[int] = None
    timestamp_end: Optional[int] = None
    image_url: Optional[str] = None
    document_title: str
    source_type: str = "custom"
    doc_type: str = "custom"
    owner_user_id: Optional[int] = None
    doc_metadata: Optional[dict] = None
    chunk_metadata: Optional[dict] = None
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
    chunk_metadata: Optional[dict] = None


class DocumentImportRequest(BaseModel):
    title: str
    subject: Optional[str] = None                  # ds/co/os/cn
    doc_type: str = "custom"                        # real_exam_question / user_note / wiki / custom
    source_type: str = "custom"                     # pdf / md / image / bilibili ...
    source_url: Optional[str] = None
    owner_user_id: Optional[int] = None             # null = 公共；用户笔记传 user_id
    knowledge_point_id: Optional[int] = None
    doc_metadata: Optional[dict] = None
    chunks: list[ChunkCreateRequest] = Field(default_factory=list)


class DocumentImportResponse(BaseModel):
    document_id: int
    chunks_created: int
    message: str
