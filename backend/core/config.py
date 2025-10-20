"""Application configuration settings."""

from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Logging
    log_level: str = Field("INFO", alias="LOG_LEVEL")

    # Model configuration
    model_config = ConfigDict(env_file=".env", extra="ignore")
