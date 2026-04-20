"""Retry avec backoff exponentiel pour les appels reseau."""

import asyncio
from typing import Any, Callable, TypeVar

from scraper.utils.logger import get_logger

logger = get_logger()

T = TypeVar("T")


async def with_retry(
    func: Callable[..., Any],
    *args: Any,
    max_attempts: int = 3,
    base_delay: float = 5.0,
    description: str = "operation",
    **kwargs: Any,
) -> Any:
    """Execute une fonction async avec retry + backoff exponentiel.

    Delays : base_delay, base_delay*2, base_delay*4, ...
    """
    for attempt in range(1, max_attempts + 1):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            if attempt == max_attempts:
                logger.error(
                    f"Retry: {description} echec definitif apres {max_attempts} tentatives: {e}"
                )
                raise
            delay = base_delay * (2 ** (attempt - 1))
            logger.warning(
                f"Retry: {description} tentative {attempt}/{max_attempts} "
                f"echouee ({type(e).__name__}: {str(e)[:80]}), "
                f"retry dans {delay:.0f}s"
            )
            await asyncio.sleep(delay)
