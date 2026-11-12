"""Application configuration loaded only from server-side environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Market Research BI Agent"
    api_v1_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:3000"
    database_url: str = "sqlite:///./research_agent.db"
    gemini_api_key: str | None = None
    tavily_api_key: str | None = None
    gemini_model: str = "gemini-flash-lite-latest"
    min_sources_per_task: int = 2
    max_research_attempts: int = 2

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
