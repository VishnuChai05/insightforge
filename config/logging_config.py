"""
Project Prism — Logging Configuration

Sets up structured logging with rich console output.
"""

import logging
import sys
from rich.logging import RichHandler

from config.settings import settings


def setup_logging() -> logging.Logger:
    """Configure and return the root Project Prism logger."""

    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # Root logger
    logger = logging.getLogger("Project Prism")
    logger.setLevel(log_level)

    # Clear existing handlers
    logger.handlers.clear()

    # Rich console handler
    console_handler = RichHandler(
        level=log_level,
        rich_tracebacks=True,
        show_time=True,
        show_path=False,
        markup=True,
    )
    console_handler.setFormatter(
        logging.Formatter("%(message)s", datefmt="[%X]")
    )
    logger.addHandler(console_handler)

    # File handler
    file_handler = logging.FileHandler("Project Prism.log", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a child logger under the Project Prism namespace."""
    return logging.getLogger(f"Project Prism.{name}")
