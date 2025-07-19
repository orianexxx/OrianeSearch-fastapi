"""
Logging Configuration

Provides structured logging setup with JSON formatting and multiple output options.
"""
import logging
import logging.handlers
import sys
import json
from pathlib import Path
from typing import Any, Dict, Optional, Union, List

import structlog
from structlog.types import FilteringBoundLogger, WrappedLogger
from app.core.config import get_settings

# Configure structlog processors
def add_app_context(logger: WrappedLogger, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Add application context to log records."""
    settings = get_settings()
    event_dict['app'] = settings.PROJECT_NAME
    event_dict['version'] = settings.VERSION
    event_dict['environment'] = settings.ENVIRONMENT
    return event_dict

def add_correlation_id(logger: WrappedLogger, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Add correlation ID if available."""
    # Try to get correlation ID from context
    correlation_id = structlog.contextvars.get_contextvars().get('correlation_id')
    if correlation_id:
        event_dict['correlation_id'] = correlation_id
    return event_dict

def setup_logging(log_level: str = "INFO") -> None:
    """Setup comprehensive logging configuration with structlog."""
    settings = get_settings()
    
    # Create logs directory if it doesn't exist
    if settings.LOG_TO_FILE:
        log_dir = Path(settings.LOG_FILE_PATH).parent
        log_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        level=getattr(logging, log_level.upper(), logging.INFO),
        handlers=[],  # We'll add handlers manually
    )
    
    # Set up root logger handlers
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    
    handlers: List[logging.Handler] = []
    
    # Console handler
    if settings.LOG_TO_STDOUT:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        handlers.append(console_handler)
    
    # File handler with rotation
    if settings.LOG_TO_FILE:
        file_handler = logging.handlers.RotatingFileHandler(
            filename=settings.LOG_FILE_PATH,
            maxBytes=settings.LOG_MAX_SIZE_MB * 1024 * 1024,  # Convert MB to bytes
            backupCount=settings.LOG_BACKUP_COUNT,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, log_level.upper()))
        handlers.append(file_handler)
    
    for handler in handlers:
        root_logger.addHandler(handler)
    
    # Configure structlog
    processors = [
        structlog.contextvars.merge_contextvars,
        add_app_context,
        add_correlation_id,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.StackInfoRenderer(),
    ]
    
    if settings.LOG_FORMAT.lower() == "json":
        processors.extend([
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer()
        ])
    else:
        processors.extend([
            structlog.processors.format_exc_info,
            structlog.dev.ConsoleRenderer(colors=True if settings.LOG_TO_STDOUT else False)
        ])
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Set third-party library log levels
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("celery").setLevel(logging.INFO)
    logging.getLogger("prometheus_client").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)

def get_logger(name: Optional[str] = None) -> FilteringBoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name or __name__)

def configure_request_logging() -> None:
    """Configure request-specific logging context."""
    # This can be called in middleware to set up request context
    pass

def bind_context(**kwargs: Any) -> None:
    """Bind context variables for structured logging."""
    for key, value in kwargs.items():
        structlog.contextvars.bind_contextvars(**{key: value})

def clear_context() -> None:
    """Clear all context variables."""
    structlog.contextvars.clear_contextvars()

def with_correlation_id(correlation_id: str) -> None:
    """Add correlation ID to logging context."""
    structlog.contextvars.bind_contextvars(correlation_id=correlation_id)
