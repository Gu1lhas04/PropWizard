from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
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
    over_odds: Optional[int]
    under_odds: Optional[int]
    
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
    
    # Get all unique player_id + market_key combinations (without grouping by point)
    # This will give us all props, and we'll deduplicate later
    active_props = db.query(PlayerProp).filter(
        PlayerProp.player_id.isnot(None),
        PlayerProp.description == "Over"
    ).all()
    
    # Group props by player_id + market_key to process each combination once
    player_stat_props = {}
    for prop in active_props:
        key = (prop.player_id, prop.market_key)
        if key not in player_stat_props:
            player_stat_props[key] = []
        player_stat_props[key].append(prop)
    
    # Process each player + stat combination
    for (player_id, market_key), props in player_stat_props.items():
        # Skip if market not in our map
        if market_key not in STAT_MAP:
            continue
            
        stat_info = STAT_MAP[market_key]
        stat_key = stat_info["key"]
        stat_label = stat_info["label"]
        
        # Get player info
        player = db.query(Player).filter(Player.id == player_id).first()
        if not player:
            continue
        
        # Get last N game logs for this player
        game_logs = db.query(PlayerGameLog).filter(
            PlayerGameLog.player_id == player_id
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
        
        # Test each line and find the best one (highest hit rate)
        best_bet = None
        best_hit_rate = 0
        
        for prop in props:
            line = prop.point
            
            # Calculate hit rate for this specific line
            hits = 0
            for log in game_logs:
                stat_value = getattr(log, stat_key, None)
                if stat_value is not None and stat_value >= line:
                    hits += 1
            
            hit_rate = hits / total_games if total_games > 0 else 0
            
            # Only consider if meets minimum threshold and is better than current best
            if hit_rate >= min_hit_rate and hit_rate > best_hit_rate:
                # Get under odds
                under_prop = db.query(PlayerProp).filter(
                    PlayerProp.player_id == player_id,
                    PlayerProp.market_key == market_key,
                    PlayerProp.point == line,
                    PlayerProp.description == "Under"
                ).first()
                
                under_odds = under_prop.price if under_prop else None
                
                best_bet = SafeBet(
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
                    over_odds=prop.price,
                    under_odds=under_odds
                )
                best_hit_rate = hit_rate
        
        # Add the best bet for this player+stat combination
        if best_bet:
            safe_bets.append(best_bet)
    
    # Sort by hit rate (descending)
    safe_bets.sort(key=lambda x: x.hit_rate, reverse=True)
    
    return safe_bets
