"""Regras das apostas: limites e se um jogo já começou."""
import re
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from models import Game

MIN_WAGER = 0.01
MAX_WAGER = 100_000.0
MAX_ITEMS_PER_BET = 15
MIN_ODDS = 1.01
MAX_ODDS = 50.0
MAX_LINE = 200.0

NBA_TZ = ZoneInfo("America/New_York")
# Estado pré-jogo da NBA, ex: "7:30 pm ET"
_TIPOFF_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})\s*([ap])m\s*ET", re.IGNORECASE)


def parse_game_date(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def game_has_started(game: Optional[Game], game_date: Optional[datetime], now_et: datetime) -> bool:
    """True se o jogo já começou/acabou (não se pode apostar nele)."""
    today_et = now_et.date()

    if game is not None:
        status = (game.status or "").strip()
        if status.lower().startswith("final"):
            return True

        game_day = game.game_date.date() if game.game_date else None
        if game_day is not None and game_day < today_et:
            return True

        match = _TIPOFF_RE.match(status)
        if match:
            if game_day is not None and game_day > today_et:
                return False
            hour, minute, ampm = int(match.group(1)), int(match.group(2)), match.group(3).lower()
            hour = hour % 12 + (12 if ampm == "p" else 0)
            tipoff = now_et.replace(hour=hour, minute=minute, second=0, microsecond=0)
            return game_day == today_et and now_et >= tipoff

        # Sem hora de início reconhecível (ex: "Q3 5:12", "Halftime") e é hoje → já começou
        if game_day == today_et and status:
            return True
        return False

    # Sem jogo na BD: usar só a data enviada
    if game_date is not None:
        if game_date.tzinfo is not None:
            game_day = game_date.astimezone(NBA_TZ).date()
        else:
            game_day = game_date.date()
        return game_day < today_et
    return False
