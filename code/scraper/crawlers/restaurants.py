"""Crawler Phase 1 — liste des top restaurants d'une ville via Crawl4AI + ScraperAPI proxy.

Gere la pagination TripAdvisor (30 restos par page, offset oa0, oa30, oa60...).
"""

import asyncio
import re
from typing import Any

from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
from lxml import html as lxml_html

from scraper.config import settings
from scraper.utils.logger import get_logger

logger = get_logger()

BASE_URL = "https://www.tripadvisor.com"
RESTOS_PER_PAGE = 30


def _get_browser_config() -> BrowserConfig:
    return BrowserConfig(
        headless=True,
        enable_stealth=True,
        proxy_config={
            "server": "http://proxy-server.scraperapi.com:8001",
            "username": "scraperapi",
            "password": settings.scraperapi_key,
        },
        verbose=False,
    )


def _get_run_config() -> CrawlerRunConfig:
    return CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        magic=True,
        simulate_user=True,
        override_navigator=True,
        delay_before_return_html=5.0,
        page_timeout=120_000,
    )


async def scrape_top_restaurants(
    city_geo_id: str,
    max_items: int = 500,
    delay_between_pages: float = 3.0,
    existing_ta_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Scrape la liste des top restaurants avec pagination.

    Args:
        city_geo_id: Code TripAdvisor de la ville (ex: 'g187147').
        max_items: Nombre max de restaurants a collecter.
        delay_between_pages: Pause entre chaque page (secondes).
        existing_ta_ids: IDs deja en BDD (pour reprise / checkpoint).

    Returns:
        Liste de dicts restaurant.
    """
    existing = existing_ta_ids or set()
    all_items: list[dict[str, Any]] = []
    offset = 0
    page_num = 0
    pages_needed = (max_items + RESTOS_PER_PAGE - 1) // RESTOS_PER_PAGE

    browser_cfg = _get_browser_config()
    run_cfg = _get_run_config()

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        while len(all_items) < max_items:
            page_num += 1
            if offset == 0:
                url = f"{BASE_URL}/Restaurants-{city_geo_id}.html"
            else:
                url = f"{BASE_URL}/Restaurants-{city_geo_id}-oa{offset}.html"

            logger.info(
                f"Phase 1 — page {page_num}/{pages_needed} (offset={offset}) — {url}"
            )

            result = await crawler.arun(url=url, config=run_cfg)

            if not result.success:
                logger.error(f"Phase 1 — echec page {page_num}: {result.error_message}")
                break

            page_items = _parse_restaurants(result.html)
            if not page_items:
                logger.info(f"Phase 1 — page {page_num} vide, fin de pagination")
                break

            new_count = 0
            for item in page_items:
                if item["ta_id"] in existing:
                    logger.debug(f"  skip (checkpoint): {item['name']}")
                    continue
                existing.add(item["ta_id"])
                item["rank"] = len(all_items) + 1
                all_items.append(item)
                new_count += 1
                if len(all_items) >= max_items:
                    break

            logger.info(
                f"Phase 1 — page {page_num}: {len(page_items)} trouves, "
                f"{new_count} nouveaux → total {len(all_items)}/{max_items}"
            )

            if len(all_items) >= max_items:
                break

            offset += RESTOS_PER_PAGE

            # Pause entre pages
            if delay_between_pages > 0:
                await asyncio.sleep(delay_between_pages)

    logger.info(f"Phase 1 terminee — {len(all_items)} restaurants collectes")
    return all_items


def _parse_restaurants(html_content: str) -> list[dict[str, Any]]:
    """Parse le HTML TripAdvisor pour extraire la liste des restaurants."""
    tree = lxml_html.fromstring(html_content)
    results = []
    links = tree.xpath('//a[contains(@href, "/Restaurant_Review-")]')
    seen_ids: set[str] = set()

    for link in links:
        href = link.get("href", "")
        name = (link.text_content() or "").strip()
        ta_id = _extract_ta_id(href)
        if not ta_id or ta_id in seen_ids:
            continue
        if not name or len(name) < 2 or len(name) > 200:
            continue
        if any(skip in href.lower() for skip in ["photo", "menu", "map"]):
            continue

        seen_ids.add(ta_id)
        full_url = href if href.startswith("http") else f"{BASE_URL}{href}"
        results.append(
            {
                "ta_id": ta_id,
                "name": name,
                "url": full_url,
                "rank": len(results) + 1,
                "rating_avg": None,
                "reviews_count": None,
            }
        )

    return results


def _extract_ta_id(url: str) -> str | None:
    match = re.search(r"-d(\d+)", url)
    return f"d{match.group(1)}" if match else None
