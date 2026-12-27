"""Configuration for Dellivery RescueAI backend."""

import os
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    PROJECT_NAME: str = "Dellivery RescueAI"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    # Environment
    ENVIRONMENT: str = Field(
        default="development",
        description="Application environment (development, staging, production)"
    )

    # Server
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port")

    # CORS
    BACKEND_CORS_ORIGINS: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        description="Comma-separated list of CORS origins"
    )

    # TMS API
    TMS_BASE_URL: str = Field(
        default="https://d2fx6o52qv8n2b.cloudfront.net",
        description="TMS sandbox API base URL"
    )
    TMS_API_KEY: str = Field(
        default="",
        description="TMS API key for sandbox authentication"
    )
    TMS_RATE_LIMIT_PER_MINUTE: int = Field(
        default=30,
        description="TMS API rate limit per minute"
    )

    # Conversation
    MAX_CONVERSATION_HISTORY: int = Field(
        default=50,
        description="Maximum conversation history entries"
    )
    REMINDER_INTERVAL_HOURS: int = Field(
        default=24,
        description="Reminder interval in hours"
    )
    MAX_REATTEMPT_DAYS: int = Field(
        default=14,
        description="Maximum days for reattempt scheduling"
    )

    # AI/LLM
    LLM_PROVIDER: str = Field(
        default="gemini",
        description="LLM provider (gemini, openai, anthropic)"
    )
    GEMINI_API_KEY: str = Field(
        default="",
        description="Gemini API key"
    )
    GEMINI_MODEL: str = Field(
        default="gemini-1.5-flash",
        description="Gemini model name"
    )

    # PII Protection
    PII_MASKING_ENABLED: bool = Field(
        default=True,
        description="Whether PII masking is enabled"
    )
    LOG_PII_MASKING: bool = Field(
        default=True,
        description="Whether PII is masked in logs"
    )

    # Safety
    ABUSE_DETECTION_ENABLED: bool = Field(
        default=True,
        description="Whether abuse detection is enabled"
    )
    MAX_ATTEMPTS_BEFORE_ESCALATION: int = Field(
        default=3,
        description="Max attempts before human escalation"
    )

    # IDempotency
    IDEMPOTENCY_KEY_TTL_SECONDS: int = Field(
        default=86400,
        description="Idempotency key TTL in seconds (24 hours)"
    )

    # File paths
    DATA_DIR: str = Field(
        default="./data",
        description="Data directory for persistence"
    )
    LOGS_DIR: str = Field(
        default="./logs",
        description="Logs directory"
    )

    # Database
    DATABASE_URL: str = Field(
        default="sqlite:///./rescueai.db",
        description="Database URL"
    )

    # Evaluation
    OPS_PASSWORD: str = ""
    EVALUATION_MODE: bool = Field(
        default=True,
        description="Whether evaluation endpoints are enabled"
    )

    class Config:
        env_file = ".env"
        case_sensitive = False


# Singleton instance
settings = Settings()