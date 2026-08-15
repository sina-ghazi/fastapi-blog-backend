
from datetime import datetime

from pydantic import BaseModel, EmailStr, SecretStr


class AuthorBase(BaseModel):
    name: str
    email: EmailStr
    bio: str | None = None
    

class AuthorCreate(AuthorBase):
    password: SecretStr

class AuthorPrivateOut(AuthorBase):
    id: str
    updated_at: datetime | None = None

class AuthorPublicOut(BaseModel):
    name: str
    id: str
    bio: str | None = None
    updated_at: datetime | None = None

class AuthorUpdate(AuthorBase):
    name: str | None = None
    email: EmailStr | None = None
    password: SecretStr | None = None
