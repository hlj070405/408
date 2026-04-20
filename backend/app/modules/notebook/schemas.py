from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class NotebookUploadResponse(BaseModel):
    id: int
    title: str
    file_type: str
    created_at: datetime

    model_config = {"from_attributes": True}


class NotebookListItem(BaseModel):
    id: int
    title: str
    file_type: str
    created_at: datetime

    model_config = {"from_attributes": True}
