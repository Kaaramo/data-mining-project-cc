"""Crawler Phase 2 — reviews d'un restaurant via Crawl4AI + ScraperAPI proxy.

Gere la pagination TripAdvisor (15 reviews par page, offset or0, or15, or30...).
La localisation de l'utilisateur est extraite directement depuis la review card.
"""

import asyncio
import hashlib
import re
from typing import Any

from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
from lxml import html as lxml_html

from scraper.config import settings
from scraper.utils.logger import get_logger

logger = get_logger()

BASE_URL = "https://www.tripadvisor.com"
REVIEWS_PER_PAGE = 15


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


async def scrape_restaurant_reviews(
    restaurant_url: str,
    max_reviews: int = 50,
    delay_between_pages: float = 3.0,
    existing_usernames: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Scrape les reviews d'un restaurant avec pagination.

    Args:
        restaurant_url: URL complete du restaurant.
        max_reviews: Nombre max de reviews a collecter.
        delay_between_pages: Pause entre chaque page (secondes).
        existing_usernames: Usernames deja scrapes (checkpoint).

    Returns:
        Liste de dicts reviews avec location_raw inline.
    """
    existing = existing_usernames or set()
    all_items: list[dict[str, Any]] = []
    offset = 0
    page_num = 0
    pages_needed = (max_reviews + REVIEWS_PER_PAGE - 1) // REVIEWS_PER_PAGE

    # Construire l'URL base (inserer l'offset avant "-Reviews-")
    base_url = _build_review_base_url(restaurant_url)

    browser_cfg = _get_browser_config()
    run_cfg = _get_run_config()

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        while len(all_items) < max_reviews:
            page_num += 1

            if offset == 0:
                url = f"{base_url}?filterLang=ALL"
            else:
                url = _insert_review_offset(base_url, offset)
                url = f"{url}?filterLang=ALL"

            logger.info(
                f"Phase 2 — page {page_num}/{pages_needed} (offset={offset})"
            )

            result = await crawler.arun(url=url, config=run_cfg)

            if not result.success:
                logger.error(f"Phase 2 — echec page {page_num}: {result.error_message}")
                break

            page_items = _parse_reviews(result.html, global_offset=len(all_items))
            if not page_items:
                logger.info(f"Phase 2 — page {page_num} vide, fin de pagination")
                break

            new_count = 0
            for item in page_items:
                if item["username"] in existing:
                    continue
                existing.add(item["username"])
                all_items.append(item)
                new_count += 1
                if len(all_items) >= max_reviews:
                    break

            logger.info(
                f"Phase 2 — page {page_num}: {len(page_items)} reviews, "
                f"{new_count} nouvelles → total {len(all_items)}/{max_reviews}"
            )

            if len(all_items) >= max_reviews:
                break
            if len(page_items) < REVIEWS_PER_PAGE:
                logger.info(f"Phase 2 — derniere page (< {REVIEWS_PER_PAGE} reviews)")
                break

            offset += REVIEWS_PER_PAGE

            if delay_between_pages > 0:
                await asyncio.sleep(delay_between_pages)

    logger.info(f"Phase 2 terminee — {len(all_items)} reviews collectees")
    return all_items


def _build_review_base_url(restaurant_url: str) -> str:
    """Normalise l'URL du restaurant pour la pagination."""
    if not restaurant_url.startswith("http"):
        restaurant_url = f"{BASE_URL}{restaurant_url}"
    # Retirer les query params existants
    return restaurant_url.split("?")[0]


def _insert_review_offset(base_url: str, offset: int) -> str:
    """Insere l'offset de pagination dans l'URL TripAdvisor.

    Pattern: .../Restaurant_Review-g...-d...-Reviews-or{offset}-Name.html
    """
    match = re.search(r"(-Reviews-)", base_url)
    if match:
        return base_url.replace("-Reviews-", f"-Reviews-or{offset}-", 1)
    # Fallback: ajouter en parametre
    return f"{base_url}?or={offset}"


def _parse_reviews(html_content: str, global_offset: int = 0) -> list[dict[str, Any]]:
    """Parse les reviewCards du HTML TripAdvisor (DOM 2025-2026)."""
    tree = lxml_html.fromstring(html_content)
    results = []

    cards = tree.xpath('//*[@data-automation="reviewCard"]')
    if not cards:
        logger.warning("Phase 2 — aucun reviewCard trouve")
        return []

    for idx, card in enumerate(cards):
        # 1. Username + profile URL
        profile_links = card.xpath('.//a[contains(@href, "/Profile/")]')
        if not profile_links:
            continue
        username = ""
        profile_url = ""
        for pl in profile_links:
            text = (pl.text_content() or "").strip()
            if text:
                username = text
                profile_url = pl.get("href", "")
                break
        if not username:
            continue

        # 2. Location inline
        location_raw = _extract_location(card, username)

        # 3. Review ID stable
        review_ta_id = hashlib.md5(
            f"{username}_{global_offset + idx}".encode()
        ).hexdigest()[:12]

        # 4. Rating depuis <title> "5 of 5 bubbles"
        rating = None
        for tel in card.xpath(".//title"):
            t = (tel.text_content() or "").strip()
            match = re.search(r"^(\d+)\s+of\s+5\s+bubble", t)
            if match:
                rating = int(match.group(1))
                break

        # 5. Review text
        text = None
        for span in card.xpath(".//span | .//div"):
            t = (span.text_content() or "").strip()
            if (
                len(t) > 40
                and "subjective opinion" not in t.lower()
                and "transparency report" not in t.lower()
                and "machine translated" not in t.lower()
            ):
                text = t
                break

        results.append(
            {
                "review_ta_id": review_ta_id,
                "username": username,
                "profile_url": profile_url,
                "location_raw": location_raw,
                "rating": rating,
                "date": None,
                "text": text,
                "lang": None,
            }
        )

    return results


def _extract_location(card, username: str) -> str | None:
    """Extrait la localisation inline de la review card."""
    spans = card.xpath(".//span")
    found_username = False
    for span in spans:
        t = (span.text_content() or "").strip()
        if t == username:
            found_username = True
            continue
        if found_username and t:
            if 3 < len(t) < 60 and "," in t and not t.isdigit():
                return t
            if 3 < len(t) < 40 and not t.isdigit() and "bubble" not in t.lower():
                if not re.match(r"^\d+$", t) and not re.match(
                    r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)", t
                ):
                    return t
            break
    return None
