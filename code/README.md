# Scraper TripAdvisor Multi-Villes

Projet Web Mining M242 — ENSA Tétouan — Exercice 1.

Extrait le classement des nationalités des clients sur TripAdvisor pour Paris, Barcelone, Tokyo, Marrakech, Casablanca.

## Quick Start

```bash
# 1. Installer les dépendances
poetry install

# 2. Installer Chromium headless (Playwright via Crawl4AI)
poetry run crawl4ai-setup

# 3. Copier le fichier d'env
cp .env.example .env

# 4. Initialiser la BDD
poetry run alembic upgrade head

# 5. Lancer le POC (1 resto, 5 reviews)
poetry run python -m scraper scrape --city paris --limit 1 --reviews-per-resto 5
```

## Commandes

| Commande | Usage |
|---|---|
| `scrape --city <name>` | Lance le scraping (Phases 1→2→3) |
| `scrape --city <name> --limit N --reviews-per-resto N` | Paramètre les volumes |

## Documentation

- [PRD](../outputs/01-PRD/PRD-TripAdvisor-Scraper-v1.0.md)
- [Sprints](../outputs/02-Planning/SPRINTS.md)
- [Sprint 1 SPEC](../outputs/03-Sprints/Sprint-01-Setup-POC/SPEC.md)
