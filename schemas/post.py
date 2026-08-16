
from datetime import datetime

from pydantic import BaseModel, field_validator


class PostBase(BaseModel):
    title: str
    content: str
    tags: set[str] = set()

class PostCreate(PostBase):
    pass

class PostUpdate(PostBase):
    title: str | None = None
    content: str | None = None
    tags: set[str] | None = None
    @field_validator("title", "content")
    @classmethod
    def must_not_be_null(cls, v):
        if v is None:
            raise ValueError("this field cannot be null")
        return v
class PostOut(PostBase):
    id: str
    author_id: str
    created_at: datetime
    updated_at: datetime | None = None
