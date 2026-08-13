from datetime import datetime

from pydantic import BaseModel


class CommentBase(BaseModel):
    author_name: str
    content: str

class CommentCreate(CommentBase):
    pass

class CommentOut(CommentBase):
    id: str
    post_id: str
    created_at: datetime
