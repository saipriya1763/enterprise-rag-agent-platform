from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    secret_key: str = "change-me-in-production"
    database_url: str = "postgresql+psycopg://nexus:nexus@localhost:5432/nexus_ai"
    redis_url: str = "redis://localhost:6379/0"
    groq_api_key: str = ""
    gemini_api_key: str = ""
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    default_model: str = "llama-3.3-70b-versatile"
    request_timeout_s: float = 30.0
    max_retries: int = 3


class ModelBudget(BaseModel):
    max_tokens: int = Field(default=1024, ge=1)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)


settings = Settings()
