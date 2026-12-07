"""Centralized environment-driven configuration for MarketMind AI."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Server-side application configuration; never exposed to the browser."""

    app_name: str = "MarketMind AI"
    app_version: str = "0.3.0"
    environment: Literal["development", "test", "staging", "production"] = "development"
    debug: bool = False

    api_v1_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:3000"
    extra_cors_origins: str = ""

    # Relational persistence (SQLite default for zero-setup local dev; PostgreSQL in production)
    database_url: str = "sqlite:///./research_agent.db"

    # Optional polyglot stores & background queue for Phase 3+
    redis_url: str | None = None
    neo4j_uri: str | None = None
    neo4j_user: str | None = None
    neo4j_password: str | None = None
    qdrant_url: str | None = None
    qdrant_collection: str = "marketmind_knowledge"

    # External AI / Search providers (strictly server-side)
    gemini_api_key: str | None = None
    tavily_api_key: str | None = None
    gemini_model: str = "gemini-flash-lite-latest"
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    llm_api_key: str | None = None
    llm_base_url: str | None = None
    llm_model: str | None = None

    # Optional API key for authenticating protected endpoints
    api_auth_key: str | None = None

    # Execution & autonomous loop guardrails
    mock_mode: bool = False
    min_sources_per_task: int = Field(default=2, ge=1, le=20)
    max_research_attempts: int = Field(default=2, ge=1, le=10)
    max_research_iterations: int = Field(default=4, ge=1, le=20)
    max_tasks_per_session: int = Field(default=15, ge=1, le=100)
    max_session_duration_seconds: int = Field(default=300, ge=10, le=3600)
    max_token_budget: int = Field(default=100_000, ge=1_000, le=5_000_000)
    request_timeout_seconds: int = Field(default=30, ge=1, le=300)
    rate_limit_requests_per_minute: int = Field(default=120, ge=1, le=10_000)

    # Observability
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_json: bool = False

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        """Return deduplicated allowed CORS origins."""
        origins = [self.frontend_origin]
        if self.extra_cors_origins:
            origins.extend(item.strip() for item in self.extra_cors_origins.split(",") if item.strip())
        return list(dict.fromkeys(origins))

    @property
    def resolved_llm_config(self) -> tuple[str | None, str | None, str, str]:
        """Return (provider, api_key, base_url, model) with automatic Groq/OpenAI-compatible support."""
        if self.groq_api_key:
            return ("groq", self.groq_api_key, "https://api.groq.com/openai/v1", self.groq_model)
        if self.llm_api_key and self.llm_base_url:
            return (
                "openai_compatible",
                self.llm_api_key,
                self.llm_base_url,
                self.llm_model or self.groq_model,
            )
        if self.gemini_api_key and self.gemini_api_key.startswith("gsk_"):
            return ("groq", self.gemini_api_key, "https://api.groq.com/openai/v1", self.groq_model)
        if self.gemini_api_key:
            return ("gemini", self.gemini_api_key, "", self.gemini_model)
        return (None, None, "", "")

    @property
    def effective_mock_mode(self) -> bool:
        """Use mock mode when explicitly enabled or when live API keys are missing."""
        has_llm = bool(self.resolved_llm_config[1])
        return self.mock_mode or not (has_llm and self.tavily_api_key)

    @property
    def database_backend(self) -> str:
        """Identify the configured relational database dialect safely."""
        if self.database_url.startswith("postgresql"):
            return "postgresql"
        if self.database_url.startswith("sqlite"):
            return "sqlite"
        return "other"

    def configured_integrations(self) -> dict[str, bool]:
        """Return safe boolean integration readiness flags without leaking secrets."""
        provider = self.resolved_llm_config[0]
        return {
            "database": bool(self.database_url),
            "gemini": provider == "gemini",
            "groq": provider == "groq",
            "openai_compatible": provider == "openai_compatible",
            "tavily": bool(self.tavily_api_key),
            "redis": bool(self.redis_url),
            "neo4j": bool(self.neo4j_uri),
            "qdrant": bool(self.qdrant_url),
            "api_auth": bool(self.api_auth_key),
        }


settings = Settings()

