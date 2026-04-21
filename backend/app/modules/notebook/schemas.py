from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class NotebookUploadResponse(BaseModel):
    id: int
    title: str
    file_type: str
    file_name: Optional[str] = None
    char_count: Optional[int] = None
    knowledge_document_id: Optional[int] = None
    chunks_created: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class NotebookListItem(BaseModel):
    id: int
    title: str
    file_type: str
    file_name: Optional[str] = None
    char_count: Optional[int] = None
    knowledge_document_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotebookDetail(NotebookListItem):
    raw_text: Optional[str] = None
