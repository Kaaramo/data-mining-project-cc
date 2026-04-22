# Data Mining Project CC — Web Mining M242

Projet académique du module **Web Mining (M242)** — ENSA Tétouan, filière Sciences des Données, Big Data & IA (2025-2026).
Encadrant : Prof. Imad Sassi.

Deux exercices de web scraping et d'automatisation de collecte de données :

1. **Exercice 1** : Scraper TripAdvisor pour extraire le classement des nationalités des clients des top restaurants de plusieurs villes.
2. **Exercice 2** : Workflow n8n multi-sources pour collecter titres et prix de produits sur 4 sites e-commerce, consolider et stocker les données.

---

## Structure du dépôt

```
.
├── code/              # Scraper Python (Exercice 1)
│   ├── scraper/       # Package principal (crawlers, parsers, services, utils)
│   ├── alembic/       # Migrations SQLite
│   ├── server.py      # API FastAPI + dashboard HTML
│   ├── static/        # Dashboard HTML/JS (front)
│   ├── tests/         # Tests pytest
│   └── pyproject.toml # Dépendances Poetry
├── n8n/               # Workflows n8n exportés (Exercice 2)
│   └── workflow-veille-prix-corsair-ddr5.json
└── README.md
```

---

## Exercice 1 — Scraper TripAdvisor multi-villes

Extraction automatisée des reviews et nationalités des clients des top 500 restaurants pour plusieurs villes (Paris, Barcelone, Tokyo, Marrakech, Casablanca).

### Stack technique

| Couche | Outil |
|---|---|
| Crawling | [Crawl4AI](https://github.com/unclecode/crawl4ai) + Playwright (Chromium headless) |
| CLI | Typer + Rich |
| Validation | Pydantic v2 |
| Persistance | SQLAlchemy async + SQLite (aiosqlite) |
| Migrations | Alembic |
| Normalisation pays | pycountry |
| UI | Dashboard HTML/JS servi par FastAPI |
| Logs | Loguru |

### Pipeline (3 phases)

1. **Phase 1** : Collecte des top restaurants d'une ville (listing TripAdvisor).
2. **Phase 2** : Pour chaque restaurant, extraction de toutes les reviews et des auteurs.
3. **Phase 3** : Pour chaque auteur, récupération de la nationalité depuis son profil, puis agrégation pour produire le classement des nationalités les plus actives.

### Quick start

```bash
cd code

# 1. Installer les dépendances
poetry install

# 2. Installer Chromium headless (Playwright via Crawl4AI)
poetry run crawl4ai-setup

# 3. Copier le fichier d'environnement
cp .env.example .env

# 4. Initialiser la base de données
poetry run alembic upgrade head

# 5. Lancer un POC (1 resto, 5 reviews)
poetry run python -m scraper scrape --city paris --limit 1 --reviews-per-resto 5

# 6. Scraping complet d'une ville
poetry run python -m scraper scrape --city paris
```

### Commandes

| Commande | Description |
|---|---|
| `scrape --city <name>` | Lance le pipeline complet (Phases 1 → 2 → 3) |
| `scrape --city <name> --limit N` | Limite le nombre de restaurants |
| `scrape --city <name> --reviews-per-resto N` | Limite le nombre de reviews par restaurant |

Villes supportées : `paris`, `barcelona`, `tokyo`, `marrakech`, `casablanca` (configurables dans `scraper/config.yaml`).

### Dashboard & API

```bash
# Lance le backend FastAPI qui sert aussi le dashboard HTML
poetry run uvicorn server:app --reload
```

Puis ouvrir **http://127.0.0.1:8000/** pour accéder au dashboard, et **http://127.0.0.1:8000/docs** pour la documentation Swagger de l'API.

---

## Exercice 2 — Workflow n8n multi-sources

Robot de veille automatisé construit sous [n8n](https://n8n.io) qui récupère périodiquement titres et prix d'un produit cible sur 4 sites différents, normalise les données dans un format unifié et les pousse vers Google Sheets ou par email.

### Workflow n8n

Produit suivi : **Corsair Vengeance DDR5 32 Go (2×16 Go) 6000 MHz CL30**.

L'export JSON du workflow est disponible dans [n8n/workflow-veille-prix-corsair-ddr5.json](n8n/workflow-veille-prix-corsair-ddr5.json).

**Import dans n8n :**

1. Ouvrir n8n → **Workflows** → **Import from File**.
2. Sélectionner `n8n/workflow-veille-prix-corsair-ddr5.json`.
3. Configurer les credentials requis (Google Sheets / SMTP selon les nœuds utilisés).
4. Activer le workflow pour démarrer la collecte planifiée.

Détails (sources choisies, stratégies d'extraction, résultats) fournis dans le rapport remis à l'encadrant.

---

## Auteurs

- Sylla Karamo
- Konaté Bachirou

Étudiants ENSA Tétouan - Filière SDBD & IA - 2025/2026.
