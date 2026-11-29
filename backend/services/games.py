"""Procura e listagem de jogos."""
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from cache import run_once_per
from models import Game
from services.errors import NotFoundError, ServiceError
from services.game_scores import update_scores_for_date

ET = ZoneInfo("America/New_York")
LISBON = ZoneInfo("Europe/Lisbon")


def find_game(db: Session, game_id) -> Game | None:
    """Find a game by nba_game_id (with/without zero-padding) or internal id."""
    game_id_str = str(game_id)
    # Try exact match on nba_game_id
    game = db.query(Game).filter(Game.nba_game_id == game_id_str).first()
    if game:
        return game
    # Try zero-padded to 10 digits (NBA format: "0022500789")
    padded = game_id_str.zfill(10)
    game = db.query(Game).filter(Game.nba_game_id == padded).first()
    if game:
        return game
    # Fallback: try internal id
    try:
        return db.query(Game).filter(Game.id == int(game_id)).first()
    except (ValueError, TypeError):
        return None



def get_game(db: Session, game_id) -> Game:
    game = find_game(db, game_id)
    if not game:
        raise NotFoundError("Game not found")
    return game


def resolve_nba_game_id(db: Session, game_id: int) -> tuple[Game | None, str]:
    """Devolve (jogo da BD ou None, id NBA de 10 dígitos)."""
    game = find_game(db, game_id)
    nba_game_id = game.nba_game_id if game else f"{game_id:010d}"
    if not nba_game_id:
        raise ServiceError("NBA Game ID not available")
    return game, nba_game_id


def serialize_game(g: Game) -> dict:
    return {
        "id": g.id,
        "nba_game_id": g.nba_game_id,
        "game_date": g.game_date,
        "status": g.status,
        "home_team": g.home_team.name if g.home_team else "Unknown",
        "home_team_image": g.home_team.image if g.home_team else None,
        "home_score": g.home_score,
        "visitor_team": g.visitor_team.name if g.visitor_team else "Unknown",
        "visitor_team_image": g.visitor_team.image if g.visitor_team else None,
        "visitor_score": g.visitor_score
    }


def game_info(game: Game) -> dict:
    return {
        "id": game.id,
        "nba_game_id": game.nba_game_id,
        "game_date": game.game_date,
        "status": game.status,
        "home_team_id": game.home_team_id,
        "home_team_name": game.home_team.name if game.home_team else "Unknown",
        "home_team_image": game.home_team.image if game.home_team else None,
        "visitor_team_id": game.visitor_team_id,
        "visitor_team_name": game.visitor_team.name if game.visitor_team else "Unknown",
        "visitor_team_image": game.visitor_team.image if game.visitor_team else None,
        "home_score": game.home_score,
        "visitor_score": game.visitor_score,
    }


def list_games(db: Session, date_str: str | None = None) -> list[dict]:
    """Jogos de um dia (calendário de Lisboa) ou, sem data, os próximos jogos."""
    query = db.query(Game)

    if date_str:
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            raise ServiceError("Invalid date format. Use YYYY-MM-DD")

        # Dia completo no fuso de Lisboa
        start_dt = datetime.combine(target_date, datetime.min.time()).replace(tzinfo=LISBON)
        end_dt = datetime.combine(target_date, datetime.max.time()).replace(tzinfo=LISBON)
        query = query.filter(Game.game_date >= start_dt, Game.game_date <= end_dt)

        # Datas passadas: preencher resultados em falta — no máximo uma vez a cada
        # 30 min por data, entre todos os processos (as recentes são do worker)
        today = datetime.now().date()
        if target_date < today and run_once_per(f"scores_check:{target_date}", 30 * 60):
            update_scores_for_date(db, target_date)
    else:
        today = datetime.now().date()
        query = query.filter(Game.game_date >= today)

        # Poucos jogos futuros na BD: ir buscar o calendário (no máximo 1x por hora)
        if query.count() < 5 and run_once_per("schedule_check:upcoming", 60 * 60):
            from services.nba_schedule import NBAScheduleService
            NBAScheduleService(db).update_upcoming_games(days=7)
            query = db.query(Game).filter(Game.game_date >= today)

    return [serialize_game(g) for g in query.order_by(Game.game_date.asc()).all()]
