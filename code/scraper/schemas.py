"""Schemas Pydantic — validation I/O crawlers."""

from datetime import datetime

from pydantic import BaseModel, Field


class RestaurantIn(BaseModel):
    ta_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    rank: int | None = None
    url: str
    rating_avg: float | None = Field(None, ge=0, le=5)
    reviews_count: int | None = Field(None, ge=0)


class ReviewIn(BaseModel):
    review_ta_id: str = Field(..., min_length=1)
    username: str = Field(..., min_length=1)
    profile_url: str | None = None
    rating: int | None = Field(None, ge=1, le=5)
    date: datetime | None = None
    text: str | None = None
    lang: str | None = None


class UserProfileIn(BaseModel):
    location_raw: str | None = None
    hometown: str | None = None


class ScrapingRunStats(BaseModel):
    city: str
    restaurants: int
    reviews: int
    users: int
    users_identified: int
    duration_seconds: float
