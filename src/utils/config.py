from typing import List, SimpleNamespace
from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
import tomllib


class Config(BaseSettings):
    """Configuration for the app."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # APP config
    APP_NAME: str
    APP_DESC: str
    VERSION: str

    # API config
    HOST: str
    PORT: int
    API_V1_STR: str
    CORS_ORIGINS: List[AnyHttpUrl]
    RATE_LIMIT_REQUESTS: int
    RATE_LIMIT_WINDOW_SECONDS: int
    API_KEY: str

    # AWS S3 config
    AWS_ACCESS_KEY_ID: str
    AWS_SECRET_ACCESS_KEY: str
    AWS_REGION: str
    AWS_BUCKET: str

    # Qdrant config
    QDRANT_URL: str
    QDRANT_KEY: str
    QDRANT_COLLECTION_FRAMES: str
    QDRANT_COLLECTION_VIDEOS: str

    # Embeddings model config
    EMBEDDING_MODEL: str
    EMBEDDING_DIMENSION: int
    EMBEDDING_BATCH_SIZE: int

    # Search config
    SEARCH_TOP_K: int
    SEARCH_SCORE_THRESHOLD: float
    SEARCH_ENABLE_RERANKING: bool

    # Logging config
    LOG_LEVEL: str
    LOG_FILE_PATH: str
    LOG_MAX_SIZE_MB: int
    LOG_TO_STDOUT: bool
    LOG_TO_FILE: bool


def get_config() -> Config:
    """Get the configuration for the app."""
    if not Path(".env").exists():
        raise RuntimeError(
            "Missing .env file.Create one from .env.sample "
            + "before starting the app."
        )
    return Config()


def read_project_metadata(
    pyproject_path: str = "pyproject.toml",
) -> tuple[str, str, str]:
    """
    Return (name, version, description) from pyproject.toml [tool.poetry].
    """
    with open(pyproject_path, "rb") as f:
        data = tomllib.load(f)
    poetry = data.get("tool", {}).get("poetry", {})
    name = str(poetry.get("name", "App"))
    version = str(poetry.get("version", "0.0.0"))
    description = str(poetry.get("description", ""))
    return name, version, description


def load_config():
    try:
        return get_config()
    except Exception:
        return SimpleNamespace(
            LOG_LEVEL="INFO",
            LOG_TO_STDOUT=True,
            LOG_TO_FILE=False,
            LOG_FILE_PATH=None,
            LOG_MAX_SIZE_MB=10,
            CORS_ORIGINS=[],
            ENABLE_METRICS=True,
        )
