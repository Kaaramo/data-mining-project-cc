"""Config Loguru — console + fichier rotatif."""

import sys
from datetime import datetime
from pathlib import Path

from loguru import logger

from scraper.config import settings

_configured = False


def configure_logger(city: str | None = None) -> None:
    """Configure Loguru avec console + fichier rotatif. Idempotent."""
    global _configured
    if _configured:
        return

    logger.remove()

    fmt = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "{message}"
    )
    logger.add(sys.stderr, level=settings.log_level, format=fmt, colorize=True)

    if city:
        logs_dir = Path("logs")
        logs_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = logs_dir / f"run_{city}_{ts}.log"
        logger.add(
            log_file,
            level="DEBUG",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
            rotation="10 MB",
            compression="gz",
            encoding="utf-8",
        )
        logger.info(f"Log file: {log_file}")

    _configured = True


def get_logger():
    """Retourne le logger Loguru configure."""
    return logger
