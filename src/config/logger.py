"""Configuración simple de logging."""

import logging
import sys

from src.config.settings import settings

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)

for _lib in ("httpx", "httpcore", "openai", "google", "urllib3"):
    logging.getLogger(_lib).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Retorna un logger con el nombre del módulo."""
    return logging.getLogger(name)
