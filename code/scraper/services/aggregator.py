"""Agregation des nationalites — ranking par ville et cross-villes."""

import pandas as pd
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from scraper.db import get_session
from scraper.utils.logger import get_logger

logger = get_logger()


async def rank_nationalities_by_city(city_name: str) -> pd.DataFrame:
    """Retourne le classement des nationalites pour une ville.

    Columns: country_iso, country_name, user_count, review_count, percentage, rank
    """
    async with get_session() as session:
        query = text("""
            SELECT
                u.country_iso,
                u.country AS country_name,
                COUNT(DISTINCT u.id) AS user_count,
                COUNT(rv.id) AS review_count
            FROM reviews rv
            JOIN users u ON rv.user_id = u.id
            JOIN restaurants r ON rv.restaurant_id = r.id
            JOIN cities c ON r.city_id = c.id
            WHERE c.name = :city_name
              AND u.country_iso IS NOT NULL
            GROUP BY u.country_iso, u.country
            ORDER BY user_count DESC
        """)
        result = await session.execute(query, {"city_name": city_name})
        rows = result.fetchall()

    if not rows:
        return pd.DataFrame(columns=["country_iso", "country_name", "user_count", "review_count", "percentage", "rank"])

    df = pd.DataFrame(rows, columns=["country_iso", "country_name", "user_count", "review_count"])
    total = df["user_count"].sum()
    df["percentage"] = (df["user_count"] / total * 100).round(2)
    df["rank"] = range(1, len(df) + 1)
    return df


async def rank_nationalities_all_cities() -> pd.DataFrame:
    """Retourne le classement global des nationalites (toutes villes confondues)."""
    async with get_session() as session:
        query = text("""
            SELECT
                u.country_iso,
                u.country AS country_name,
                COUNT(DISTINCT u.id) AS user_count,
                COUNT(rv.id) AS review_count
            FROM reviews rv
            JOIN users u ON rv.user_id = u.id
            WHERE u.country_iso IS NOT NULL
            GROUP BY u.country_iso, u.country
            ORDER BY user_count DESC
        """)
        result = await session.execute(query)
        rows = result.fetchall()

    if not rows:
        return pd.DataFrame(columns=["country_iso", "country_name", "user_count", "review_count", "percentage", "rank"])

    df = pd.DataFrame(rows, columns=["country_iso", "country_name", "user_count", "review_count"])
    total = df["user_count"].sum()
    df["percentage"] = (df["user_count"] / total * 100).round(2)
    df["rank"] = range(1, len(df) + 1)
    return df


async def cross_city_matrix() -> pd.DataFrame:
    """Retourne une matrice villes x nationalites (% users).

    Rows = villes, Columns = top 15 nationalites, Values = % des users de cette ville.
    """
    async with get_session() as session:
        query = text("""
            SELECT
                c.name AS city,
                u.country_iso,
                COUNT(DISTINCT u.id) AS user_count
            FROM reviews rv
            JOIN users u ON rv.user_id = u.id
            JOIN restaurants r ON rv.restaurant_id = r.id
            JOIN cities c ON r.city_id = c.id
            WHERE u.country_iso IS NOT NULL
            GROUP BY c.name, u.country_iso
        """)
        result = await session.execute(query)
        rows = result.fetchall()

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows, columns=["city", "country_iso", "user_count"])
    pivot = df.pivot_table(index="city", columns="country_iso", values="user_count", fill_value=0)

    # Convertir en pourcentages par ville
    totals = pivot.sum(axis=1)
    pct = pivot.div(totals, axis=0) * 100

    # Garder les top 15 nationalites (par total global)
    top_countries = pivot.sum().nlargest(15).index
    pct = pct[top_countries].round(1)

    return pct


async def get_city_stats() -> pd.DataFrame:
    """Retourne les stats par ville (restos, reviews, users, identified, coverage)."""
    async with get_session() as session:
        query = text("""
            SELECT
                c.name AS city,
                COUNT(DISTINCT r.id) AS restaurants,
                COUNT(DISTINCT rv.id) AS reviews,
                COUNT(DISTINCT u.id) AS users,
                COUNT(DISTINCT CASE WHEN u.country_iso IS NOT NULL THEN u.id END) AS identified
            FROM cities c
            LEFT JOIN restaurants r ON r.city_id = c.id
            LEFT JOIN reviews rv ON rv.restaurant_id = r.id
            LEFT JOIN users u ON rv.user_id = u.id
            GROUP BY c.name
        """)
        result = await session.execute(query)
        rows = result.fetchall()

    df = pd.DataFrame(rows, columns=["city", "restaurants", "reviews", "users", "identified"])
    df["coverage"] = (df["identified"] / df["users"].replace(0, 1) * 100).round(1)
    return df
