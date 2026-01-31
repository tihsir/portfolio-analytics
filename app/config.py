from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Database - defaults to SQLite for easy development
    # For production, set DATABASE_URL=postgresql://user:pass@host:5432/dbname
    database_url: str = "sqlite:///./portfolio_analytics.db"
    
    # Application
    app_env: str = "development"
    debug: bool = True
    
    # API
    api_title: str = "Portfolio Analytics API"
    api_version: str = "0.1.0"
    
    @property
    def is_development(self) -> bool:
        return self.app_env == "development"
    
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
