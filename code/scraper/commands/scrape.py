"""Commande CLI Typer — scrape."""

import asyncio

import typer
from rich.console import Console
from rich.table import Table

from scraper.services.scraping_service import run_scraping
from scraper.utils.logger import configure_logger, get_logger

console = Console()


def scrape_command(
    city: str = typer.Option(
        ..., "--city", help="Nom de la ville (paris, barcelone, tokyo, marrakech, casablanca)"
    ),
    limit: int = typer.Option(500, "--limit", min=1, max=500, help="Nombre max de restaurants"),
    reviews_per_resto: int = typer.Option(
        50, "--reviews-per-resto", min=1, max=200, help="Reviews max par resto"
    ),
    delay: float = typer.Option(3.0, "--delay", min=0, help="Delai entre pages (secondes)"),
) -> None:
    """Lance le pipeline de scraping pour une ville."""
    configure_logger(city=city)
    logger = get_logger()

    console.print(f"\n[bold cyan]Scraping TripAdvisor — {city}[/bold cyan]")
    console.print(f"  Restaurants: {limit} max | Reviews/resto: {reviews_per_resto} | Delay: {delay}s\n")

    try:
        stats = asyncio.run(
            run_scraping(
                city_name=city,
                limit=limit,
                reviews_per_resto=reviews_per_resto,
                delay=delay,
            )
        )
    except ValueError as e:
        console.print(f"[bold red]Erreur:[/bold red] {e}")
        raise typer.Exit(code=1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interruption — donnees deja stockees en BDD[/yellow]")
        raise typer.Exit(code=0)
    except Exception as e:
        logger.exception(f"Echec du scraping: {e}")
        console.print(f"[bold red]Echec:[/bold red] {e}")
        raise typer.Exit(code=2)

    _print_summary(stats)


def _print_summary(stats) -> None:
    table = Table(title=f"Scraping termine — {stats.city}", show_header=False)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green", justify="right")

    table.add_row("Restaurants scrapes", str(stats.restaurants))
    table.add_row("Reviews collectees", str(stats.reviews))
    table.add_row("Users crees", str(stats.users))
    pct = (stats.users_identified / stats.users * 100) if stats.users else 0
    table.add_row("Nationalites identifiees", f"{stats.users_identified} ({pct:.0f}%)")

    minutes = int(stats.duration_seconds // 60)
    secs = stats.duration_seconds % 60
    if minutes > 0:
        table.add_row("Duree totale", f"{minutes}m {secs:.0f}s")
    else:
        table.add_row("Duree totale", f"{secs:.1f}s")

    console.print()
    console.print(table)
