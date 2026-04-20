"""Configuration — settings Pydantic et chargement des villes."""

from pathlib import Path
from typing import Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings chargés depuis .env."""

    database_url: str = Field(default="sqlite+aiosqlite:///data/raw.sqlite")
    log_level: str = Field(default="INFO")
    scraperapi_key: str = Field(default="")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()


CONFIG_YAML_PATH = Path(__file__).parent / "config.yaml"


def load_cities() -> list[dict[str, Any]]:
    """Charge la liste des 5 villes depuis config.yaml."""
    with CONFIG_YAML_PATH.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["cities"]


def get_city(name: str) -> dict[str, Any]:
    """Retourne la config d'une ville par son nom (ex: 'paris')."""
    cities = load_cities()
    for city in cities:
        if city["name"] == name.lower():
            return city
    valid_names = ", ".join(c["name"] for c in cities)
    raise ValueError(f"Ville inconnue '{name}'. Valeurs autorisees: {valid_names}")
