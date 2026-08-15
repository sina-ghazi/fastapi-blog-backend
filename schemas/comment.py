from datetime import datetime

from pydantic import BaseModel


class CommentBase(BaseModel):
    content: str

class CommentCreate(CommentBase):
    pass

class CommentOut(CommentBase):
    author_name: str
    author_id: str
    id: str
    post_id: str
    created_at: datetime
