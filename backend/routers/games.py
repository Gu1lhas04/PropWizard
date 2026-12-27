"""Rotas de jogos. Só HTTP: a lógica está em services/."""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from clients import nba_live
from database import get_db
from models import Player
from services import game_analysis, games, live_format
from services.lineup_matching import enrich_lineups
from services.lineups_scraper import get_lineups_for_teams

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/games", tags=["Games"])


@router.get("/")
def get_games(date_str: str | None = None, db: Session = Depends(get_db)):
    return games.list_games(db, date_str)


@router.get("/{game_id}/lineups")
def get_game_lineups(game_id: int, db: Session = Depends(get_db)):
    """Lineups (scraping da Rotowire) ligados aos jogadores da BD."""
    game = games.get_game(db, game_id)

    away_team = game.visitor_team.name if game.visitor_team else "Unknown"
    home_team = game.home_team.name if game.home_team else "Unknown"
    game_date_str = game.game_date.strftime("%Y-%m-%d") if game.game_date else None

    try:
        lineups_data = get_lineups_for_teams(away_team, home_team, game_date_str)
        team_ids = [tid for tid in (game.visitor_team_id, game.home_team_id) if tid]
        db_players = []
        for tid in team_ids:
            db_players.extend(db.query(Player).filter(Player.team_id == tid).all())
        enrich_lineups(lineups_data, db_players)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching lineups: {e!s}") from e

    return {
        "game_id": game_id,
        "away_team": away_team,
        "home_team": home_team,
        "game_date": game_date_str,
        "lineups": lineups_data,
    }


@router.get("/{game_id}/info")
def get_game_info(game_id: str, db: Session = Depends(get_db)):
    """Metadados de um jogo (sem chamadas externas)."""
    return games.game_info(games.get_game(db, game_id))


@router.get("/{game_id}/head-to-head")
def get_head_to_head(game_id: int, db: Session = Depends(get_db)):
    return game_analysis.head_to_head(db, games.get_game(db, game_id))


@router.get("/{game_id}/top-props")
def get_game_top_props(game_id: int, lookback: int = 10, db: Session = Depends(get_db)):
    return game_analysis.top_props(db, games.get_game(db, game_id), lookback)


@router.get("/{game_id}/blowout-risk")
def get_blowout_risk(game_id: int, db: Session = Depends(get_db)):
    return game_analysis.blowout_risk(db, games.get_game(db, game_id))


@router.get("/{game_id}/boxscore")
def get_game_boxscore(game_id: int, db: Session = Depends(get_db)):
    """Boxscore ao vivo (cache Redis mantida pelo worker)."""
    game, nba_game_id = games.resolve_nba_game_id(db, game_id)
    try:
        data = nba_live.get_boxscore(nba_game_id)
        return live_format.format_boxscore(data, game_id, nba_game_id, game.status if game else "Unknown")
    except Exception as e:
        logger.warning(f"Error fetching boxscore: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/{game_id}/shots")
def get_game_shots(game_id: int, db: Session = Depends(get_db)):
    """Lançamentos do jogo (a partir do play-by-play ao vivo)."""
    _, nba_game_id = games.resolve_nba_game_id(db, game_id)
    try:
        return live_format.extract_shots(nba_live.get_playbyplay(nba_game_id))
    except Exception as e:
        logger.warning(f"Error fetching shots: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching boxscore: {e!s}") from e


@router.get("/{game_id}/playbyplay")
def get_game_playbyplay(game_id: int, db: Session = Depends(get_db)):
    """Play-by-play: endpoint live; para jogos antigos, playbyplayv2."""
    _, nba_game_id = games.resolve_nba_game_id(db, game_id)
    try:
        try:
            plays = live_format.format_live_plays(nba_live.get_playbyplay(nba_game_id))
        except Exception as e:
            logger.warning(f"Live endpoint failed, trying playbyplayv2: {e}")
            plays = live_format.format_v2_plays(nba_live.get_playbyplay_v2(nba_game_id))
    except Exception as e:
        logger.warning(f"Error fetching play-by-play: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching play-by-play: {e!s}") from e

    return {"game_id": game_id, "nba_game_id": nba_game_id, "plays": plays}
