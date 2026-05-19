"""
Structured logging configuration for TravelGuide.

Usage (in every module):
    from utils.logger import get_logger
    logger = get_logger(__name__)

Call configure_logging() once at application startup in main.py.
"""

import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    """Configure the root logger with a structured format.

    Args:
        level: Log level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    """
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Avoid duplicate handlers on repeated calls (e.g., during testing)
    if not root_logger.handlers:
        root_logger.addHandler(handler)
    else:
        root_logger.handlers[0] = handler

    # Suppress overly verbose third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("langchain").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger for use in any module.

    Example:
        logger = get_logger(__name__)
        logger.info("Tool called: split_squad_budget | input=%s", input_dict)
        logger.error("Tool failed: %s | error=%s", tool_name, str(e))
    """
    return logging.getLogger(name)
