"""Rate limiter — delai configurable entre requetes."""

import asyncio
import random

from scraper.utils.logger import get_logger

logger = get_logger()


class RateLimiter:
    """Impose un delai aleatoire entre chaque appel pour eviter le ban."""

    def __init__(self, delay_min: float = 2.0, delay_max: float = 5.0):
        self.delay_min = delay_min
        self.delay_max = delay_max
        self._call_count = 0

    async def wait(self) -> None:
        """Attend un delai aleatoire entre delay_min et delay_max."""
        delay = random.uniform(self.delay_min, self.delay_max)
        self._call_count += 1
        logger.debug(f"RateLimiter: pause {delay:.1f}s (call #{self._call_count})")
        await asyncio.sleep(delay)

    @property
    def call_count(self) -> int:
        return self._call_count
