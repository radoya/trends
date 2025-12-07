import os
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # Server Config
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 60
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    
    # Default Trends Config
    DEFAULT_TIMEFRAME: str = "now 7-d"
    DEFAULT_GEO: str = "US"
    DEFAULT_HL: str = "en-US"
    DEFAULT_TZ: int = 360
    
    # Security
    ALLOWED_ORIGINS: str = "*"
    API_KEY_HEADER: str = "X-API-Key"
    API_KEY: str = "" # Optional: if set, requires this key in headers

    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings():
    return Settings()

