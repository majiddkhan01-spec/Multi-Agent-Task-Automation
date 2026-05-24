from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Multi-Agent Task Automation Platform"
    database_url: str = Field(default="sqlite:///./tasks.db", alias="DATABASE_URL")
    llm_provider: str = Field(default="auto", alias="LLM_PROVIDER")
    groq_api_key: str | None = Field(default=None, alias="GROQ_API_KEY")
    groq_model: str = Field(default="llama-3.3-70b-versatile", alias="GROQ_MODEL")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    api_base_url: str = Field(default="http://127.0.0.1:8000", alias="API_BASE_URL")


@lru_cache
def get_settings() -> Settings:
    return Settings()
