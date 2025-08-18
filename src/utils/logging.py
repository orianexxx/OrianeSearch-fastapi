import logging
import sys
from logging.handlers import RotatingFileHandler
from typing import Iterable, Optional

import structlog


def _coerce_level(level: str) -> int:
    """Return a valid logging level from string, defaulting to INFO."""
    if not isinstance(level, str):
        return logging.INFO
    return getattr(logging, level.upper(), logging.INFO)


def _remove_all_handlers(logger: logging.Logger) -> None:
    for handler in list(logger.handlers):
        logger.removeHandler(handler)


def _build_handlers(
    *,
    to_stdout: bool,
    to_file: bool,
    file_path: Optional[str],
    max_bytes: int,
    backup_count: int,
    level: int,
) -> Iterable[logging.Handler]:
    handlers: list[logging.Handler] = []

    formatter = logging.Formatter("%(message)s")

    if to_stdout:
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setLevel(level)
        stream_handler.setFormatter(formatter)
        handlers.append(stream_handler)

    if to_file and file_path:
        file_handler = RotatingFileHandler(
            file_path, maxBytes=max_bytes, backupCount=backup_count
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        handlers.append(file_handler)

    return handlers


def setup_logging(
    level: str = "INFO",
    *,
    to_stdout: bool = True,
    to_file: bool = False,
    file_path: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,
    backup_count: int = 5,
) -> None:
    """Configure stdlib logging and structlog.

    - Emits JSON logs via structlog processors
    - Supports stdout and optional rotating file output
    - Safe to call multiple times (e.g., on reload)
    """

    numeric_level = _coerce_level(level)

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    _remove_all_handlers(root_logger)

    for handler in _build_handlers(
        to_stdout=to_stdout,
        to_file=to_file,
        file_path=file_path,
        max_bytes=max_bytes,
        backup_count=backup_count,
        level=numeric_level,
    ):
        root_logger.addHandler(handler)

    # Reduce noisy third-party loggers but keep propagation
    for noisy_logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access", "asyncio"):
        noisy_logger = logging.getLogger(noisy_logger_name)
        noisy_logger.setLevel(numeric_level)
        noisy_logger.propagate = True

    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
