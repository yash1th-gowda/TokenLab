"""Logging helpers shared by the TokenLab command-line interface."""

import logging


def configure_logging(level: int = logging.INFO) -> None:
    """Configure concise console logging for the application."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def get_logger(name: str) -> logging.Logger:
    """Return a logger under the TokenLab namespace."""
    return logging.getLogger(f"TokenLab.{name}")
