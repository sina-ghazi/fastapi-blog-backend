
from datetime import datetime

from pydantic import BaseModel, EmailStr, SecretStr, computed_field, field_validator

from enums import Role
from utils.image_utils import PROFILE_PICS_DIR


class AuthorBase(BaseModel):
    name: str
    email: EmailStr
    bio: str | None = None
    

class AuthorCreate(AuthorBase):
    password: SecretStr


class AuthorPublicOut(BaseModel):
    name: str
    id: str
    role: Role
    bio: str | None = None
    updated_at: datetime | None = None
    image_filename: str | None = None

    @computed_field
    def image_path(self) -> str:
        if self.image_filename:
            return (PROFILE_PICS_DIR / self.image_filename).as_posix()
        return (PROFILE_PICS_DIR / "default.jpg").as_posix()
    
class AuthorPrivateOut(AuthorPublicOut):
    email: EmailStr
    

class AuthorUpdate(AuthorBase):
    name: str | None = None
    email: EmailStr | None = None
    

    @field_validator("name", "email")
    @classmethod
    def must_not_be_null(cls, v):
        if v is None:
            raise ValueError("this field cannot be null")
        return v


class ChangePassword(BaseModel):
    current_password: SecretStr
    new_password: SecretStr

    