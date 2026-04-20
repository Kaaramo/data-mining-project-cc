"""FastAPI backend — API pour le dashboard."""

import asyncio
import sys
from pathlib import Path

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="TripAdvisor Scraper API")

# Serve static files (frontend)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")


@app.get("/")
async def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/api/cities")
async def get_cities():
    """Stats par ville."""
    from scraper.services.aggregator import get_city_stats
    df = await get_city_stats()
    if df.empty:
        return []
    return df.to_dict(orient="records")


@app.get("/api/nationalities/{city}")
async def get_nationalities(city: str):
    """Ranking nationalites pour une ville."""
    from scraper.services.aggregator import rank_nationalities_by_city
    df = await rank_nationalities_by_city(city)
    if df.empty:
        return []
    return df.to_dict(orient="records")


@app.get("/api/nationalities-global")
async def get_nationalities_global():
    """Ranking nationalites global."""
    from scraper.services.aggregator import rank_nationalities_all_cities
    df = await rank_nationalities_all_cities()
    if df.empty:
        return []
    return df.to_dict(orient="records")


@app.get("/api/heatmap")
async def get_heatmap():
    """Matrice cross-villes."""
    from scraper.services.aggregator import cross_city_matrix
    df = await cross_city_matrix()
    if df.empty:
        return {"cities": [], "countries": [], "values": []}
    return {
        "cities": df.index.tolist(),
        "countries": df.columns.tolist(),
        "values": df.values.tolist(),
    }


@app.get("/api/restaurants/{city}")
async def get_restaurants(city: str):
    """Liste des restaurants d'une ville."""
    from sqlalchemy import text
    from scraper.db import get_session
    async with get_session() as s:
        r = await s.execute(text("""
            SELECT r.rank, r.name, r.ta_id,
                   COUNT(rv.id) AS reviews,
                   ROUND(AVG(rv.rating), 1) AS avg_rating
            FROM restaurants r
            JOIN cities c ON r.city_id = c.id
            LEFT JOIN reviews rv ON rv.restaurant_id = r.id
            WHERE c.name = :city
            GROUP BY r.id ORDER BY r.rank
        """), {"city": city})
        rows = r.fetchall()
    return [dict(zip(["rank", "name", "ta_id", "reviews", "avg_rating"], row)) for row in rows]


@app.post("/api/scrape")
async def launch_scrape(city: str = "paris", limit: int = 50, reviews_per_resto: int = 15, delay: float = 3.0):
    """Lance le scraping (synchrone pour simplifier)."""
    from scraper.services.scraping_service import run_scraping
    from scraper.utils.logger import configure_logger
    configure_logger(city=city)
    try:
        stats = await run_scraping(city_name=city, limit=limit, reviews_per_resto=reviews_per_resto, delay=delay)
        return stats.model_dump()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/export/{city}")
async def export_city_csv(city: str):
    """Exporte les nationalites en CSV."""
    from scraper.services.exporter import export_city
    files = await export_city(city)
    path = files.get("nationalities")
    if path and path.exists():
        return FileResponse(path, filename=path.name, media_type="text/csv")
    raise HTTPException(404, "No data")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=False, loop="asyncio")
