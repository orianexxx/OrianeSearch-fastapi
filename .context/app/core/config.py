"""
Application configuration settings.
"""

import os
from functools import lru_cache
from typing import List, Optional, Annotated
from pydantic import validator, AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    # Project metadata
    PROJECT_NAME: str = "OrianeSearch FastAPI"
    PROJECT_DESCRIPTION: str = (
        "OrianeSearch API is a cutting-edge FastAPI application offering AI-driven search capabilities using vector embeddings. It supports advanced image and video processing, semantic search, and content management with seamless cloud integration and asynchronous processing."
    )
    VERSION: str = "1.0.0"

    # API configuration
    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False

    # CORS
    BACKEND_CORS_ORIGINS_STR: str = Field(default="", env="BACKEND_CORS_ORIGINS")

    @property
    def BACKEND_CORS_ORIGINS(self) -> List[str]:
        # First try the field value
        cors_str = self.BACKEND_CORS_ORIGINS_STR
        # If empty, try to read directly from environment
        if not cors_str:
            cors_str = os.getenv("BACKEND_CORS_ORIGINS", "")

        if not cors_str:
            return []
        return [i.strip() for i in cors_str.split(",")]

    # API Key Authentication
    API_KEY: Optional[str] = None

    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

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
    CELERY_ACCEPT_CONTENT_STR: str = Field(default="json", env="CELERY_ACCEPT_CONTENT")

    @property
    def CELERY_ACCEPT_CONTENT(self) -> List[str]:
        if not self.CELERY_ACCEPT_CONTENT_STR:
            return ["json"]
        return [i.strip() for i in self.CELERY_ACCEPT_CONTENT_STR.split(",")]

    CELERY_TIMEZONE: str = "UTC"
    CELERY_ENABLE_UTC: bool = True
    CELERY_TASK_TRACK_STARTED: bool = True
    CELERY_TASK_TIME_LIMIT: int = 3600  # 1 hour
    CELERY_TASK_SOFT_TIME_LIMIT: int = 3300  # 55 minutes
    CELERY_WORKER_PREFETCH_MULTIPLIER: int = 1
    CELERY_WORKER_MAX_TASKS_PER_CHILD: int = 1000

    # Vector Embeddings Configuration
    EMBEDDING_MODEL: str = "jinaai/jina-clip-v2"
    EMBEDDING_DIMENSION: int = 512
    EMBEDDING_BATCH_SIZE: int = 32
    MODEL_OUTPUT_DIM: int = 512

    # Search Configuration
    SEARCH_TOP_K: int = 10
    SEARCH_SCORE_THRESHOLD: float = 0.7
    SEARCH_ENABLE_RERANKING: bool = True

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

    # @validator("AWS_S3_BUCKET_NAME", pre=True)
    # def check_aws_credentials(cls, v: str, values: dict) -> str:
    #     if values.get("AWS_ACCESS_KEY_ID") and values.get("AWS_SECRET_ACCESS_KEY"):
    #         return v
    #     raise ValueError("AWS credentials are required")

    @validator("CELERY_BROKER_URL", pre=True)
    def assemble_celery_broker_url(
        cls, v: Optional[str], values: dict
    ) -> Optional[str]:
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
    def assemble_celery_result_backend(
        cls, v: Optional[str], values: dict
    ) -> Optional[str]:
        if isinstance(v, str):
            return v

        # Use the same as broker URL for simplicity
        return values.get("CELERY_BROKER_URL")

    # Type conversion validators for when env_parse_values=False
    @validator("PORT", pre=True)
    def convert_port(cls, v):
        if isinstance(v, str):
            return int(v)
        return v

    @validator("DEBUG", pre=True)
    def convert_debug(cls, v):
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return v

    @validator(
        "RATE_LIMIT_REQUESTS",
        "RATE_LIMIT_WINDOW_SECONDS",
        "REDIS_PORT",
        "REDIS_DB",
        "LOG_MAX_SIZE_MB",
        "LOG_BACKUP_COUNT",
        "CELERY_TASK_TIME_LIMIT",
        "CELERY_TASK_SOFT_TIME_LIMIT",
        "CELERY_WORKER_PREFETCH_MULTIPLIER",
        "CELERY_WORKER_MAX_TASKS_PER_CHILD",
        "EMBEDDING_DIMENSION",
        "EMBEDDING_BATCH_SIZE",
        "SEARCH_TOP_K",
        pre=True,
    )
    def convert_int_fields(cls, v):
        if isinstance(v, str):
            return int(v)
        return v

    @validator(
        "LOG_TO_STDOUT",
        "LOG_TO_FILE",
        "ENABLE_METRICS",
        "METRICS_INCLUDE_IN_SCHEMA",
        "CELERY_ENABLE_UTC",
        "CELERY_TASK_TRACK_STARTED",
        "SEARCH_ENABLE_RERANKING",
        pre=True,
    )
    def convert_bool_fields(cls, v):
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return v

    @validator("SEARCH_SCORE_THRESHOLD", pre=True)
    def convert_float_fields(cls, v):
        if isinstance(v, str):
            return float(v)
        return v

    # Environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        env_parse_values=True,  # Enable parsing to read env vars
        env_parse_none_str="",
        extra="ignore",  # Ignore extra fields instead of forbidding them
        env_file_encoding="utf-8",
    )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    # Ensure .env file is loaded
    import os
    from pathlib import Path
    from dotenv import load_dotenv

    # Find .env file in project root
    current_dir = Path(__file__).parent.parent.parent
    env_file = current_dir / ".env"
    if env_file.exists():
        load_dotenv(env_file, override=False)

    return Settings()
