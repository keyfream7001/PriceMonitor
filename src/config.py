"""Configuration management for Price Monitor Bot."""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class Settings(BaseSettings):
    """Application settings."""
    
    # Telegram
    telegram_bot_token: str = Field(default="", env="TELEGRAM_BOT_TOKEN")
    
    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./price_monitor.db",
        env="DATABASE_URL"
    )
    
    # Scheduling
    check_interval: int = Field(default=3600, env="CHECK_INTERVAL")  # 1 hour
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # Paths
    base_dir: Path = Path(__file__).parent.parent
    data_dir: Path = base_dir / "data"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()

# Ensure data directory exists
settings.data_dir.mkdir(exist_ok=True)
