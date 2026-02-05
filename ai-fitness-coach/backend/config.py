"""
Configuration module for AI Fitness Coach backend.
Loads environment variables and provides configuration settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)


class Config:
    """Application configuration settings."""

    # Anthropic API
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

    # Garmin Connect
    GARMIN_EMAIL: str = os.getenv("GARMIN_EMAIL", "")
    GARMIN_PASSWORD: str = os.getenv("GARMIN_PASSWORD", "")

    # Apple Calendar (CalDAV)
    APPLE_CALENDAR_URL: str = os.getenv(
        "APPLE_CALENDAR_URL", "https://caldav.icloud.com/"
    )
    APPLE_CALENDAR_USERNAME: str = os.getenv("APPLE_CALENDAR_USERNAME", "")
    APPLE_CALENDAR_APP_PASSWORD: str = os.getenv("APPLE_CALENDAR_APP_PASSWORD", "")

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "sqlite:///./ai_fitness_coach.db"
    )

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

    # API Settings
    API_HOST: str = os.getenv("API_HOST", "127.0.0.1")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))

    # Claude Model
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"

    @classmethod
    def validate(cls) -> list[str]:
        """Validate required configuration values."""
        missing = []
        if not cls.ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")
        return missing


config = Config()
