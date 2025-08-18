from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from utils.config import get_config
from utils.logging import setup_logging, get_logger


_config = get_config()

# Configure logging using values from config when available
setup_logging(
    level=getattr(_config, "LOG_LEVEL", "INFO"),
    to_stdout=getattr(_config, "LOG_TO_STDOUT", True),
    to_file=getattr(_config, "LOG_TO_FILE", False),
    file_path=getattr(_config, "LOG_FILE_PATH", None),
    max_bytes=int(getattr(_config, "LOG_MAX_SIZE_MB", 10)) * 1024 * 1024,
)
logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Create the FastAPI application."""
    application = FastAPI(
        title=_config.APP_NAME,
        description=_config.APP_DESC,
        version=_config.VERSION,
        debug=_config.LOG_LEVEL.upper() == "DEBUG",
    )

    # CORS
    if getattr(_config, "CORS_ORIGINS", None):
        application.add_middleware(
            CORSMiddleware,
            allow_origins=[str(o) for o in _config.CORS_ORIGINS],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # Metrics (default to enabled if not specified in config)
    if bool(getattr(_config, "ENABLE_METRICS", True)):
        Instrumentator().instrument(application).expose(application)

    @application.get("/health")
    async def health():
        return {
            "status": "healthy",
            "service": _config.APP_NAME,
            "version": _config.VERSION,
        }

    @application.get("/ready")
    async def ready():
        return {"ready": True}

    return application


app = create_app()
