"""Service d'orchestration du scraping — Sprint 2.

Gere : pagination, checkpoints (reprise), progress bars, rate limiting, retry.
"""

import time
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from scraper.config import get_city
from scraper.crawlers.restaurants import scrape_top_restaurants
from scraper.crawlers.reviews import scrape_restaurant_reviews
from scraper.db import get_session
from scraper.models import City, Restaurant, Review, User
from scraper.parsers.country_normalizer import get_country_name, normalize_country
from scraper.schemas import RestaurantIn, ReviewIn, ScrapingRunStats
from scraper.utils.logger import get_logger
from scraper.utils.progress import console, create_progress
from scraper.utils.retry import with_retry

logger = get_logger()


async def run_scraping(
    city_name: str,
    limit: int = 500,
    reviews_per_resto: int = 50,
    delay: float = 3.0,
) -> ScrapingRunStats:
    """Execute le pipeline complet pour une ville.

    Phase 1 : scrape top restaurants avec pagination (checkpoint sur ta_id).
    Phase 2 : pour chaque resto, scrape reviews avec pagination + nationalite inline.
    """
    start = time.time()
    city_cfg = get_city(city_name)
    logger.info(f"City: {city_cfg['name']} ({city_cfg['ta_geo_id']})")

    async with get_session() as session:
        city = await _upsert_city(session, city_cfg)
        logger.info(f"City record OK (id={city.id})")

        # --- Phase 1 : Restaurants (avec checkpoint) ---
        existing_ta_ids = await _get_existing_ta_ids(session, city.id)
        if existing_ta_ids:
            logger.info(f"Checkpoint: {len(existing_ta_ids)} restos deja en BDD, skip")

        remaining = limit - len(existing_ta_ids)
        if remaining > 0:
            raw_restos = await with_retry(
                scrape_top_restaurants,
                city_cfg["ta_geo_id"],
                max_items=limit,
                delay_between_pages=delay,
                existing_ta_ids=existing_ta_ids,
                max_attempts=3,
                base_delay=10.0,
                description=f"Phase 1 restos {city_name}",
            )
            stored_restos = await _store_restaurants(session, city.id, raw_restos)
            await session.commit()
            logger.info(f"Phase 1 — {len(stored_restos)} nouveaux restos stockes")
        else:
            logger.info("Phase 1 — tous les restos deja en BDD (checkpoint)")

        # Charger tous les restos de la ville pour Phase 2
        all_restos = await _get_all_restaurants(session, city.id)
        logger.info(f"Phase 2 — {len(all_restos)} restos a traiter")

        # --- Phase 2 : Reviews par resto (avec checkpoint + progress) ---
        progress = create_progress()
        with progress:
            task = progress.add_task(
                f"[green]Reviews {city_name}", total=len(all_restos)
            )
            for idx, resto in enumerate(all_restos):
                # Checkpoint : combien de reviews deja stockees pour ce resto ?
                existing_count = await _count_reviews_for_restaurant(session, resto.id)
                if existing_count >= reviews_per_resto:
                    progress.update(task, advance=1)
                    continue

                existing_usernames = await _get_existing_usernames_for_restaurant(
                    session, resto.id
                )

                try:
                    raw_reviews = await with_retry(
                        scrape_restaurant_reviews,
                        resto.url,
                        max_reviews=reviews_per_resto,
                        delay_between_pages=delay,
                        existing_usernames=existing_usernames,
                        max_attempts=3,
                        base_delay=10.0,
                        description=f"Reviews {resto.name[:30]}",
                    )
                    await _store_reviews_with_location(session, resto.id, raw_reviews)
                    await session.commit()
                except Exception as e:
                    logger.error(f"Echec reviews {resto.name}: {e} — skip")

                progress.update(task, advance=1)

        # --- Stats finales ---
        resto_count = len(all_restos)
        review_count = await _count_reviews_for_city(session, city.id)
        user_count = await _count_users_for_city(session, city.id)
        identified = await _count_identified_users(session, city.id)

    duration = time.time() - start
    return ScrapingRunStats(
        city=city_cfg["name"],
        restaurants=resto_count,
        reviews=review_count,
        users=user_count,
        users_identified=identified,
        duration_seconds=round(duration, 2),
    )


# ======================== Helpers BDD ========================


async def _upsert_city(session: AsyncSession, city_cfg: dict[str, Any]) -> City:
    stmt = select(City).where(City.name == city_cfg["name"])
    result = await session.execute(stmt)
    city = result.scalar_one_or_none()
    if city:
        return city
    city = City(
        name=city_cfg["name"],
        country=city_cfg["country"],
        ta_geo_id=city_cfg["ta_geo_id"],
    )
    session.add(city)
    await session.flush()
    return city


async def _get_existing_ta_ids(session: AsyncSession, city_id: int) -> set[str]:
    stmt = select(Restaurant.ta_id).where(Restaurant.city_id == city_id)
    result = await session.execute(stmt)
    return {row[0] for row in result.all()}


async def _get_all_restaurants(session: AsyncSession, city_id: int) -> list[Restaurant]:
    stmt = (
        select(Restaurant)
        .where(Restaurant.city_id == city_id)
        .order_by(Restaurant.rank)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def _store_restaurants(
    session: AsyncSession, city_id: int, raw: list[dict[str, Any]]
) -> list[Restaurant]:
    stored = []
    for item in raw:
        try:
            data = RestaurantIn(**item)
        except ValidationError as e:
            logger.warning(f"Restaurant ignore — validation: {e}")
            continue
        stmt = select(Restaurant).where(Restaurant.ta_id == data.ta_id)
        result = await session.execute(stmt)
        resto = result.scalar_one_or_none()
        if resto is None:
            resto = Restaurant(
                city_id=city_id,
                ta_id=data.ta_id,
                name=data.name,
                rank=data.rank,
                url=data.url,
                rating_avg=data.rating_avg,
                reviews_count=data.reviews_count,
            )
            session.add(resto)
            await session.flush()
            logger.info(f"Restaurant stored: {data.name} (rank={data.rank})")
        stored.append(resto)
    return stored


async def _count_reviews_for_restaurant(session: AsyncSession, restaurant_id: int) -> int:
    stmt = select(func.count(Review.id)).where(Review.restaurant_id == restaurant_id)
    result = await session.execute(stmt)
    return result.scalar() or 0


async def _get_existing_usernames_for_restaurant(
    session: AsyncSession, restaurant_id: int
) -> set[str]:
    stmt = (
        select(User.username)
        .join(Review, Review.user_id == User.id)
        .where(Review.restaurant_id == restaurant_id)
    )
    result = await session.execute(stmt)
    return {row[0] for row in result.all()}


async def _store_reviews_with_location(
    session: AsyncSession, restaurant_id: int, raw: list[dict[str, Any]]
) -> int:
    count = 0
    for idx, item in enumerate(raw, start=1):
        try:
            data = ReviewIn(**item)
        except ValidationError as e:
            logger.warning(f"Review ignoree — validation: {e}")
            continue

        location_raw = item.get("location_raw")
        iso = normalize_country(location_raw) if location_raw else None
        country_name = get_country_name(iso)

        # Upsert user
        stmt = select(User).where(User.username == data.username)
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()

        if user is None:
            user = User(
                username=data.username,
                profile_url=data.profile_url,
                location_raw=location_raw,
                country_iso=iso,
                country=country_name,
            )
            session.add(user)
            await session.flush()
        elif location_raw and not user.country_iso:
            user.location_raw = location_raw
            user.country_iso = iso
            user.country = country_name
            await session.flush()

        review = Review(
            restaurant_id=restaurant_id,
            user_id=user.id,
            rating=data.rating,
            text=data.text,
            lang=data.lang,
        )
        session.add(review)
        count += 1
    await session.flush()
    return count


async def _count_reviews_for_city(session: AsyncSession, city_id: int) -> int:
    stmt = (
        select(func.count(Review.id))
        .join(Restaurant, Restaurant.id == Review.restaurant_id)
        .where(Restaurant.city_id == city_id)
    )
    result = await session.execute(stmt)
    return result.scalar() or 0


async def _count_users_for_city(session: AsyncSession, city_id: int) -> int:
    stmt = (
        select(func.count(func.distinct(User.id)))
        .join(Review, Review.user_id == User.id)
        .join(Restaurant, Restaurant.id == Review.restaurant_id)
        .where(Restaurant.city_id == city_id)
    )
    result = await session.execute(stmt)
    return result.scalar() or 0


async def _count_identified_users(session: AsyncSession, city_id: int) -> int:
    stmt = (
        select(func.count(func.distinct(User.id)))
        .join(Review, Review.user_id == User.id)
        .join(Restaurant, Restaurant.id == Review.restaurant_id)
        .where(Restaurant.city_id == city_id, User.country_iso.isnot(None))
    )
    result = await session.execute(stmt)
    return result.scalar() or 0
