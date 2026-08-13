
from pydantic import BaseModel, EmailStr


class AuthorBase(BaseModel):
    name: str
    email: EmailStr
    bio: str | None = None
    updated_at: str | None = None

class AuthorCreate(AuthorBase):
    pass

class AuthorOut(AuthorBase):
    id: str

class AuthorUpdate(AuthorBase):
    name: str | None = None
    email: EmailStr | None = None
