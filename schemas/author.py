
from datetime import datetime

from pydantic import BaseModel, EmailStr, SecretStr, field_validator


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

    @field_validator("name", "email", "password")
    @classmethod
    def must_not_be_null(cls, v):
        if v is None:
            raise ValueError("this field cannot be null")
        return v