"""Export des donnees en CSV et JSON."""

import json
from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from scraper.db import get_session
from scraper.utils.logger import get_logger

logger = get_logger()

EXPORTS_DIR = Path("exports")


async def export_city(city_name: str) -> dict[str, Path]:
    """Exporte les donnees d'une ville en CSV."""
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    files = {}

    async with get_session() as session:
        # Restaurants
        df = await _query_to_df(session, """
            SELECT r.rank, r.ta_id, r.name, r.url, r.rating_avg, r.reviews_count
            FROM restaurants r JOIN cities c ON r.city_id = c.id
            WHERE c.name = :city ORDER BY r.rank
        """, {"city": city_name})
        path = EXPORTS_DIR / f"restaurants_{city_name}.csv"
        df.to_csv(path, index=False, encoding="utf-8")
        files["restaurants"] = path

        # Reviews
        df = await _query_to_df(session, """
            SELECT u.username, u.country_iso, u.location_raw,
                   rv.rating, rv.text, r.name AS restaurant
            FROM reviews rv
            JOIN users u ON rv.user_id = u.id
            JOIN restaurants r ON rv.restaurant_id = r.id
            JOIN cities c ON r.city_id = c.id
            WHERE c.name = :city
        """, {"city": city_name})
        path = EXPORTS_DIR / f"reviews_{city_name}.csv"
        df.to_csv(path, index=False, encoding="utf-8")
        files["reviews"] = path

        # Nationalites ranking
        df = await _query_to_df(session, """
            SELECT u.country_iso, u.country AS country_name,
                   COUNT(DISTINCT u.id) AS user_count,
                   COUNT(rv.id) AS review_count
            FROM reviews rv
            JOIN users u ON rv.user_id = u.id
            JOIN restaurants r ON rv.restaurant_id = r.id
            JOIN cities c ON r.city_id = c.id
            WHERE c.name = :city AND u.country_iso IS NOT NULL
            GROUP BY u.country_iso, u.country
            ORDER BY user_count DESC
        """, {"city": city_name})
        if not df.empty:
            total = df["user_count"].sum()
            df["percentage"] = (df["user_count"] / total * 100).round(2)
            df["rank"] = range(1, len(df) + 1)
        path = EXPORTS_DIR / f"nationalities_{city_name}.csv"
        df.to_csv(path, index=False, encoding="utf-8")
        files["nationalities"] = path

    logger.info(f"Export {city_name}: {len(files)} fichiers dans {EXPORTS_DIR}/")
    return files


async def _query_to_df(session: AsyncSession, query: str, params: dict) -> pd.DataFrame:
    result = await session.execute(text(query), params)
    rows = result.fetchall()
    cols = result.keys()
    return pd.DataFrame(rows, columns=cols)
