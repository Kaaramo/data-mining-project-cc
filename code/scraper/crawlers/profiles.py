"""Crawler Phase 3 — profil utilisateur (nationalite via location) via ScraperAPI."""

from typing import Any
from urllib.parse import quote_plus

import httpx
from lxml import html as lxml_html

from scraper.config import settings
from scraper.utils.logger import get_logger

logger = get_logger()

BASE_URL = "https://www.tripadvisor.com"
SCRAPERAPI = "https://api.scraperapi.com"


async def scrape_user_profile(profile_url: str) -> dict[str, Any]:
    """Scrape le profil d'un utilisateur TripAdvisor via ScraperAPI.

    Retourne {'location_raw': ..., 'hometown': ...}.
    """
    if not profile_url.startswith("http"):
        profile_url = f"{BASE_URL}{profile_url}"

    api_url = (
        f"{SCRAPERAPI}?api_key={settings.scraperapi_key}"
        f"&url={quote_plus(profile_url)}"
    )
    logger.debug(f"Phase 3 — scraping {profile_url}")

    async with httpx.AsyncClient(timeout=90) as client:
        resp = await client.get(api_url, follow_redirects=True)

    if resp.status_code != 200:
        logger.warning(f"Phase 3 — echec profil HTTP {resp.status_code} ({profile_url})")
        return {"location_raw": None, "hometown": None}

    return _parse_profile(resp.text)


def _parse_profile(html_content: str) -> dict[str, Any]:
    """Parse le HTML d'un profil TripAdvisor pour extraire la localisation."""
    tree = lxml_html.fromstring(html_content)

    location = None

    # Strategy 1: look for location span/div
    loc_els = tree.xpath(
        '//span[contains(@class, "location")]'
        '|//div[contains(@class, "location")]'
        '|//span[contains(@class, "hometown")]'
        '|//div[contains(@class, "hometown")]'
    )
    for el in loc_els:
        text = (el.text_content() or "").strip()
        if text and len(text) > 1 and len(text) < 100:
            location = text
            break

    # Strategy 2: look for links to Tourism pages (e.g., /Tourism-g187147-Paris.html)
    if not location:
        tourism_links = tree.xpath('//a[contains(@href, "/Tourism-")]')
        for link in tourism_links:
            text = (link.text_content() or "").strip()
            if text and len(text) > 1 and len(text) < 100:
                location = text
                break

    # Strategy 3: search for common location patterns in text
    if not location:
        all_text = tree.text_content()
        # Look for "From: City, Country" patterns
        import re

        match = re.search(r"(?:From|Lives in|Hometown)[:\s]+([A-Z][^.\n]{2,50})", all_text)
        if match:
            location = match.group(1).strip()

    return {"location_raw": location, "hometown": None}
