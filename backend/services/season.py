"""Época atual da NBA.

A época regular começa em outubro: de outubro a dezembro estamos na época
"AAAA-(AAAA+1)", de janeiro a setembro na "(AAAA-1)-AAAA". Pode ser forçada com
a variável NBA_SEASON (ex: NBA_SEASON=2025-26) para reprocessar uma época antiga.
"""
import os
from datetime import date, datetime

SEASON_START_MONTH = 10


def current_season(today: date | None = None) -> str:
    override = os.getenv("NBA_SEASON", "").strip()
    if override:
        return override
    today = today or date.today()
    start_year = today.year if today.month >= SEASON_START_MONTH else today.year - 1
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def season_start_year(season: str | None = None) -> int:
    return int((season or current_season())[:4])


def current_season_dates(today: date | None = None) -> tuple[datetime, datetime]:
    """Início (≈20 out) e fim (≈15 abr) da época regular atual."""
    start_year = season_start_year(current_season(today))
    return datetime(start_year, 10, 20), datetime(start_year + 1, 4, 15)
