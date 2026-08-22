from pydantic import EmailStr, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )
    secret_key: SecretStr
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    mongo_url: str = "mongodb://localhost:27017"
    db_name: str
    redis_url: str = "redis://localhost:6379"
    max_upload_size_bytes: int = 5 * 1024 * 1024
    first_superuser_email: EmailStr
    first_superuser_password: SecretStr
settings = Settings() # type: ignore[call-arg]

