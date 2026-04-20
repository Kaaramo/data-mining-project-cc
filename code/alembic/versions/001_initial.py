"""initial

Revision ID: 001
Revises:
Create Date: 2026-04-16
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "cities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("country", sa.String(), nullable=False),
        sa.Column("ta_geo_id", sa.String(), nullable=False),
        sa.UniqueConstraint("name", name="uq_cities_name"),
    )

    op.create_table(
        "restaurants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("city_id", sa.Integer(), sa.ForeignKey("cities.id"), nullable=False),
        sa.Column("ta_id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=True),
        sa.Column("url", sa.String(), nullable=False),
        sa.Column("rating_avg", sa.Float(), nullable=True),
        sa.Column("reviews_count", sa.Integer(), nullable=True),
        sa.Column("scraped_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("ta_id", name="uq_restaurants_ta_id"),
    )
    op.create_index("idx_restaurant_city", "restaurants", ["city_id"])

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(), nullable=False),
        sa.Column("profile_url", sa.String(), nullable=True),
        sa.Column("location_raw", sa.String(), nullable=True),
        sa.Column("country", sa.String(), nullable=True),
        sa.Column("country_iso", sa.String(length=2), nullable=True),
        sa.Column("scraped_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("username", name="uq_users_username"),
    )
    op.create_index("ix_users_country_iso", "users", ["country_iso"])

    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "restaurant_id", sa.Integer(), sa.ForeignKey("restaurants.id"), nullable=False
        ),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("date", sa.DateTime(), nullable=True),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("lang", sa.String(length=5), nullable=True),
        sa.Column("scraped_at", sa.DateTime(), nullable=True),
    )
    op.create_index("idx_review_restaurant", "reviews", ["restaurant_id"])
    op.create_index("idx_review_user", "reviews", ["user_id"])


def downgrade() -> None:
    op.drop_index("idx_review_user", table_name="reviews")
    op.drop_index("idx_review_restaurant", table_name="reviews")
    op.drop_table("reviews")
    op.drop_index("ix_users_country_iso", table_name="users")
    op.drop_table("users")
    op.drop_index("idx_restaurant_city", table_name="restaurants")
    op.drop_table("restaurants")
    op.drop_table("cities")
