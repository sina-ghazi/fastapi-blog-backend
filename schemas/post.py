
from datetime import datetime

from pydantic import BaseModel


class PostBase(BaseModel):
    title: str
    content: str
    tags: set[str] = set()

class PostCreate(PostBase):
    author_id: str

class PostUpdate(PostBase):
    title: str | None = None
    content: str | None = None
    tags: set[str] | None = None

class PostOut(PostBase):
    id: str
    author_id: str
    created_at: datetime
    updated_at: datetime | None = None
    
