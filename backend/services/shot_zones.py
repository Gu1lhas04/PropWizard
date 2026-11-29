"""Zonas de lançamento: do jogador e as que o próximo adversário mais concede."""
import logging
from datetime import datetime

import pandas as pd
from sqlalchemy import or_
from sqlalchemy.orm import Session

import nba_requests
from cache import STALE_PREFIX, cache_get, refresh
from clients import nba_stats
from models import Game, Player
from services.errors import NotFoundError, ServiceError

logger = logging.getLogger(__name__)

SHOT_ZONE_CACHE_TTL = 6 * 3600  # 6 horas
DEF_ZONE_CACHE_TTL = 6 * 3600

ZONE_ORDER = [
    "Restricted Area", "In The Paint (Non-RA)", "Mid-Range",
    "Left Corner 3", "Right Corner 3", "Left Above Break 3", "Right Above Break 3",
]


def aggregate_zones(shots_df, include_unordered: bool = False) -> list[dict]:
    """Agrega lançamentos por zona. "Above the Break 3" é dividido em esquerda/direita
    pelo LOC_X (< 0 = esquerda). Com include_unordered, zonas fora do ZONE_ORDER
    (ex: Backcourt) vêm no fim."""
    zones: dict[str, dict] = {}
    for _, row in shots_df.iterrows():
        zone = str(row.get("SHOT_ZONE_BASIC", "Unknown"))
        made = int(row.get("SHOT_MADE_FLAG", 0))
        shot_type = str(row.get("SHOT_TYPE", "2PT Field Goal"))
        pts_value = 3 if "3PT" in shot_type else 2
        if zone == "Above the Break 3":
            loc_x = row.get("LOC_X", 0)
            zone = "Left Above Break 3" if (loc_x is not None and float(loc_x) < 0) else "Right Above Break 3"
        if zone not in zones:
            zones[zone] = {"attempts": 0, "made": 0, "points": 0}
        zones[zone]["attempts"] += 1
        zones[zone]["made"] += made
        zones[zone]["points"] += made * pts_value

    def entry(zone_name, z):
        fg_pct = round(z["made"] / z["attempts"], 3) if z["attempts"] > 0 else 0
        return {"zone": zone_name, "attempts": z["attempts"], "made": z["made"],
                "points": z["points"], "fg_pct": fg_pct}

    zone_list = [entry(name, zones[name]) for name in ZONE_ORDER if name in zones]
    if include_unordered:
        zone_list += [entry(name, z) for name, z in zones.items() if name not in ZONE_ORDER]
    return zone_list


def _shots_dataframe(data: dict) -> pd.DataFrame:
    result_set = data["resultSets"][0]
    return pd.DataFrame(result_set["rowSet"], columns=result_set["headers"])


ZONES_STALE_TTL = 7 * 24 * 3600
LOADING_MESSAGE = "Dados da NBA a carregar — tenta daqui a alguns segundos"


def _cached_or_request(key: str, kind: str, **params):
    """Devolve a cache (ou a cópia antiga) e, se for preciso, pede ao worker para atualizar."""
    value = cache_get(key)
    if value is not None:
        return value
    nba_requests.request(kind, **params)
    stale = cache_get(STALE_PREFIX + key)
    if stale is not None:
        return stale
    raise ServiceError(LOADING_MESSAGE, 503)


# --- worker: vai à NBA e guarda em cache ------------------------------------

def refresh_player_zones(player_id: int) -> dict:
    def compute():
        shots_df = _shots_dataframe(nba_stats.fetch_shotchart(player_id=player_id))
        zones = [] if shots_df.empty else aggregate_zones(shots_df, include_unordered=True)
        return {"player_id": player_id, "zones": zones}
    return refresh(f"shot_zones:{player_id}", compute, SHOT_ZONE_CACHE_TTL, stale_ttl=ZONES_STALE_TTL)


def refresh_team_def_zones(nba_team_id: int, team_name: str) -> dict:
    def compute():
        shots_df = _shots_dataframe(nba_stats.fetch_shotchart(opponent_team_id=nba_team_id))
        zones = [] if shots_df.empty else aggregate_zones(shots_df)
        return {"team_id": nba_team_id, "team_name": team_name, "zones": zones}
    return refresh(f"def_zones:{nba_team_id}", compute, DEF_ZONE_CACHE_TTL, stale_ttl=ZONES_STALE_TTL)


# --- API: só cache -----------------------------------------------------------

def shot_zones(db: Session, player_id: int) -> dict:
    """Zonas de lançamento do jogador na época (ShotChartDetail, cache 6h)."""
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise NotFoundError("Player not found")
    return _cached_or_request(f"shot_zones:{player_id}", "shot_zones", player_id=player_id)


def _nba_team_id(team_name: str) -> int | None:
    from nba_api.stats.static import teams as nba_teams_static
    name = team_name.lower()
    for t in nba_teams_static.get_teams():
        if (t["full_name"].lower() == name
                or t["nickname"].lower() in name
                or t["abbreviation"].lower() in name):
            return t["id"]
    return None


def opponent_defensive_zones(db: Session, player_id: int) -> dict:
    """Zonas onde o próximo adversário do jogador concede mais (cache 6h por equipa)."""
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player or not player.team_id:
        raise NotFoundError("Player or team not found")

    now = datetime.now()
    ng = db.query(Game).filter(
        or_(Game.home_team_id == player.team_id, Game.visitor_team_id == player.team_id),
        Game.game_date >= now,
        ~Game.status.ilike("%final%"),
    ).order_by(Game.game_date.asc()).first()
    if not ng:
        raise NotFoundError("No upcoming game found")

    opp_team = ng.visitor_team if ng.home_team_id == player.team_id else ng.home_team
    if not opp_team:
        raise NotFoundError("Opponent team not found")

    nba_team_id = _nba_team_id(opp_team.name)
    if not nba_team_id:
        raise NotFoundError(f"Could not map team '{opp_team.name}' to NBA ID")

    return _cached_or_request(f"def_zones:{nba_team_id}", "def_zones",
                              nba_team_id=nba_team_id, team_name=opp_team.name)
