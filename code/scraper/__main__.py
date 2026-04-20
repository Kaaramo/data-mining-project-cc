"""Entry point CLI — python -m scraper."""

import typer

from scraper.commands.scrape import scrape_command

app = typer.Typer(
    name="scraper",
    help="Scraper TripAdvisor multi-villes — ENSA Tetouan Web Mining M242",
    no_args_is_help=True,
)

app.command(name="scrape")(scrape_command)


if __name__ == "__main__":
    app()
