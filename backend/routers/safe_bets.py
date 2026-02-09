from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Player, PlayerProp, PlayerGameLog
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter(prefix="/safe-bets", tags=["safe-bets"])

class SafeBet(BaseModel):
    player_id: int
    player_name: str
    player_image: Optional[str]
    team_name: str
    team_image: Optional[str]
    stat_type: str
    stat_label: str
    line: float
    hit_rate: float  # 0.0 to 1.0
    hits: int  # number of games hit
    total_games: int  # total games analyzed
    player_avg: float
    over_odds: Optional[float]
    under_odds: Optional[float]

    class Config:
        from_attributes = True

# Mapping of stat types to their keys in GameLog
STAT_MAP = {
    "player_points": {"key": "pts", "label": "PTS"},
    "player_rebounds": {"key": "reb", "label": "REB"},
    "player_assists": {"key": "ast", "label": "AST"},
    "player_threes": {"key": "fg3m", "label": "3PM"},
    "player_blocks": {"key": "blk", "label": "BLK"},
    "player_steals": {"key": "stl", "label": "STL"},
    "player_points_rebounds_assists": {"key": "pts_ast_reb", "label": "PTS+AST+REB"},
    "player_points_assists": {"key": "pts_ast", "label": "PTS+AST"},
    "player_points_rebounds": {"key": "pts_reb", "label": "PTS+REB"},
    "player_rebounds_assists": {"key": "ast_reb", "label": "REB+AST"},
}

@router.get("/", response_model=List[SafeBet])
def get_safe_bets(
    min_hit_rate: float = 0.8,
    lookback_games: int = 10,
    min_games: int = 5,
    db: Session = Depends(get_db)
):
    """
    Analyze all players with active props and return safe bets.

    Args:
        min_hit_rate: Minimum hit rate to qualify as safe (default 0.8 = 80%)
        lookback_games: Number of recent games to analyze (default 10)
        min_games: Minimum games played to qualify (default 5)
    """
    safe_bets = []

    # Get all props that have a player_id
    active_props = db.query(PlayerProp).filter(
        PlayerProp.player_id.isnot(None)
    ).all()

    # Process each prop
    for prop in active_props:
        market_key = prop.market_key

        # Skip if market not in our map
        if market_key not in STAT_MAP:
            continue

        stat_info = STAT_MAP[market_key]
        stat_key = stat_info["key"]
        stat_label = stat_info["label"]

        # Get player info
        player = db.query(Player).filter(Player.id == prop.player_id).first()
        if not player:
            continue

        # Get last N game logs for this player
        game_logs = db.query(PlayerGameLog).filter(
            PlayerGameLog.player_id == prop.player_id
        ).order_by(PlayerGameLog.game_date.desc()).limit(lookback_games).all()

        # Skip if not enough games
        if len(game_logs) < min_games:
            continue

        # Calculate player average
        total_stat = 0
        for log in game_logs:
            stat_value = getattr(log, stat_key, None)
            if stat_value is not None:
                total_stat += stat_value

        total_games = len(game_logs)
        player_avg = total_stat / total_games if total_games > 0 else 0

        line = prop.line

        # Calculate hit rate for this line
        hits = 0
        for log in game_logs:
            stat_value = getattr(log, stat_key, None)
            if stat_value is not None and stat_value >= line:
                hits += 1

        hit_rate = hits / total_games if total_games > 0 else 0

        # Only consider if meets minimum threshold
        if hit_rate >= min_hit_rate:
            safe_bets.append(SafeBet(
                player_id=player.id,
                player_name=player.name,
                player_image=player.image,
                team_name=player.team.name if player.team else "Unknown",
                team_image=player.team.image if player.team else None,
                stat_type=market_key,
                stat_label=stat_label,
                line=line,
                hit_rate=hit_rate,
                hits=hits,
                total_games=total_games,
                player_avg=round(player_avg, 1),
                over_odds=prop.over_odds,
                under_odds=prop.under_odds
            ))

    # Sort by hit rate (descending)
    safe_bets.sort(key=lambda x: x.hit_rate, reverse=True)

    return safe_bets
