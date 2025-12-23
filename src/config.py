"""Configuration module using Pydantic Settings."""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Telegram
    telegram_bot_token: str = Field(..., description="Telegram Bot Token from @BotFather")
    
    # API Keys
    coingecko_api_key: str = Field(default="", description="CoinGecko API key (optional)")
    cmc_api_key: str = Field(default="", description="CoinMarketCap API key (fallback)")
    
    # Monitoring
    check_interval: int = Field(default=60, ge=30, description="Price check interval in seconds")
    alert_cooldown_minutes: int = Field(default=5, ge=1, description="Cooldown between repeated alerts")
    
    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/alerts.db",
        description="SQLAlchemy async database URL"
    )
    
    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    
    # API URLs
    coingecko_base_url: str = "https://api.coingecko.com/api/v3"
    cmc_base_url: str = "https://pro-api.coinmarketcap.com/v1"
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore"
    }


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
