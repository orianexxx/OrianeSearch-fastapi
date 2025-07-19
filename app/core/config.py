"""
Application configuration settings.
"""
import os
from functools import lru_cache
from typing import List, Optional
from pydantic import BaseSettings, validator, AnyHttpUrl


class Settings(BaseSettings):
    """Application settings."""

    # Project metadata
    PROJECT_NAME: str = "FastAPI Application"
    PROJECT_DESCRIPTION: str = "A modern FastAPI application"
    VERSION: str = "1.0.0"

    # API configuration
    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False

    # CORS
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = []

    @validator("BACKEND_CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v: str | List[str]) -> List[str] | str:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # Security
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days
    ALGORITHM: str = "HS256"
    
    # API Key Authentication
    API_KEY: Optional[str] = None
    
    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Database
    DATABASE_URL: Optional[str] = None
    POSTGRES_HOST: Optional[str] = None
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: Optional[str] = None
    POSTGRES_USER: Optional[str] = None
    POSTGRES_PASSWORD: Optional[str] = None

    @validator("DATABASE_URL", pre=True)
    def assemble_db_connection(cls, v: Optional[str], values: dict) -> str:
        if isinstance(v, str):
            return v

        # Build DATABASE_URL from components if not provided directly
        host = values.get("POSTGRES_HOST")
        port = values.get("POSTGRES_PORT", 5432)
        db = values.get("POSTGRES_DB")
        user = values.get("POSTGRES_USER")
        password = values.get("POSTGRES_PASSWORD")

        if all([host, db, user, password]):
            return f"postgresql://{user}:{password}@{host}:{port}/{db}"

        return "sqlite:///./app.db"  # Default to SQLite for development

    # AWS
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: Optional[str] = "us-east-1"
    AWS_S3_BUCKET_NAME: Optional[str] = None

    # Qdrant
    QDRANT_URL: Optional[str] = None
    QDRANT_KEY: Optional[str] = None

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # json or text
    LOG_FILE_PATH: str = "logs/app.log"
    LOG_MAX_SIZE_MB: int = 10
    LOG_BACKUP_COUNT: int = 5
    LOG_TO_STDOUT: bool = True
    LOG_TO_FILE: bool = True

    # Monitoring and Metrics
    ENABLE_METRICS: bool = True
    METRICS_PATH: str = "/metrics"
    METRICS_INCLUDE_IN_SCHEMA: bool = False
    
    # Redis (required for Celery)
    REDIS_URL: Optional[str] = None
    REDIS_HOST: Optional[str] = None
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    # Celery Configuration
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_RESULT_SERIALIZER: str = "json"
    CELERY_ACCEPT_CONTENT: List[str] = ["json"]
    CELERY_TIMEZONE: str = "UTC"
    CELERY_ENABLE_UTC: bool = True
    CELERY_TASK_TRACK_STARTED: bool = True
    CELERY_TASK_TIME_LIMIT: int = 3600  # 1 hour
    CELERY_TASK_SOFT_TIME_LIMIT: int = 3300  # 55 minutes
    CELERY_WORKER_PREFETCH_MULTIPLIER: int = 1
    CELERY_WORKER_MAX_TASKS_PER_CHILD: int = 1000

    @validator("REDIS_URL", pre=True)
    def assemble_redis_connection(cls, v: Optional[str], values: dict) -> Optional[str]:
        if isinstance(v, str):
            return v

        host = values.get("REDIS_HOST")
        port = values.get("REDIS_PORT", 6379)
        db = values.get("REDIS_DB", 0)

        if host:
            return f"redis://{host}:{port}/{db}"

        return None

    @validator("AWS_S3_BUCKET_NAME", pre=True)
    def check_aws_credentials(cls, v: str, values: dict) -> str:
        if values.get("AWS_ACCESS_KEY_ID") and values.get("AWS_SECRET_ACCESS_KEY"):
            return v
        raise ValueError("AWS credentials are required")

    @validator("CELERY_BROKER_URL", pre=True)
    def assemble_celery_broker_url(cls, v: Optional[str], values: dict) -> Optional[str]:
        if isinstance(v, str):
            return v
        
        # Use Redis URL if available
        redis_url = values.get("REDIS_URL")
        if redis_url:
            return redis_url
        
        # Build from Redis components
        host = values.get("REDIS_HOST")
        port = values.get("REDIS_PORT", 6379)
        db = values.get("REDIS_DB", 0)
        
        if host:
            return f"redis://{host}:{port}/{db}"
        
        return None
    
    @validator("CELERY_RESULT_BACKEND", pre=True)
    def assemble_celery_result_backend(cls, v: Optional[str], values: dict) -> Optional[str]:
        if isinstance(v, str):
            return v
        
        # Use the same as broker URL for simplicity
        return values.get("CELERY_BROKER_URL")

    # Environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
