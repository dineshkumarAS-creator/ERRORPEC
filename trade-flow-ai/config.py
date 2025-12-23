import os
from pathlib import Path
# Load .env explicitly and allow it to override existing environment variables
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, List, Any

BASE_DIR = Path(__file__).resolve().parent
# Load the project's .env explicitly and override any existing environment variables
load_dotenv(dotenv_path=BASE_DIR / ".env", override=True)

class Settings(BaseSettings):
    # Core
    PROJECT_NAME: str = "TradeFlow AI"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    APP_NAME: str = "TradeFlow AI"
    DEBUG: bool = True
    
    # Security
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Specific keys found in .env
    JWT_SECRET_KEY: Optional[str] = None
    JWT_ALGORITHM: Optional[str] = "HS256"
    
    # Database - Supabase PostgreSQL via pooler
    # Format example (do NOT include pgbouncer URL parameter):
    # postgresql+psycopg2://postgres.ftmfspwxrqfftgokwwxg:<PASSWORD>@aws-0-ap-south-1.pooler.supabase.com:6543/postgres
    DATABASE_URL: Optional[str] = None
    
    # Supabase
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None
    STORAGE_BUCKET: Optional[str] = None
    STORAGE_REGION: Optional[str] = None
    
    # AI
    GEMINI_API_KEY: Optional[str] = None
    ENABLE_AI_EXTRACTION: bool = True
    
    # Infrastructure
    REDIS_URL: Optional[str] = None
    
    # Email
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAIL_FROM: Optional[str] = None
    ENABLE_EMAIL_NOTIFICATIONS: bool = False
    ENABLE_SMS_NOTIFICATIONS: bool = False
    
    # Logging & Operations
    LOG_LEVEL: str = "INFO"
    LOG_FILE: Optional[str] = None
    ENCRYPTION_KEY: Optional[str] = None
    RATE_LIMIT_PER_MINUTE: int = 100
    
    # CORS
    CORS_ORIGINS: Any = []

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        case_sensitive=False
    )

settings = Settings(_env_file=str(BASE_DIR / ".env"), _env_file_encoding="utf-8")

# Set JWT secret key if not provided explicitly
settings.JWT_SECRET_KEY = settings.JWT_SECRET_KEY or settings.SECRET_KEY
