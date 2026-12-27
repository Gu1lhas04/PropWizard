"""Operações sobre apostas: colocar, histórico, cancelar e stats ao vivo."""
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from clients import nba_live
from models import Bet, BetItem, Game, Player, PlayerGameLog, Team, User, Wallet
from services.bet_grading import extract_live_stats
from services.bet_rules import NBA_TZ, game_has_started, parse_game_date
from services.errors import ServiceError

logger = logging.getLogger(__name__)

MAX_LIVE_GAMES = 15
MAX_LIVE_PLAYERS = 60


def place_bet(db: Session, user: User, bet_data) -> dict:
    seen = set()
    for item in bet_data.items:
        key = (item.player_id, item.stat_key)
        if key in seen:
            raise ServiceError("A mesma prop não pode aparecer duas vezes na aposta", 400)
        seen.add(key)

    player_ids = {item.player_id for item in bet_data.items}
    found = {pid for (pid,) in db.query(Player.id).filter(Player.id.in_(player_ids)).all()}
    missing = player_ids - found
    if missing:
        raise ServiceError("Jogador inválido na aposta", 400)

    game_ids = {item.game_id for item in bet_data.items if item.game_id}
    games = {}
    if game_ids:
        games = {g.nba_game_id: g for g in db.query(Game).filter(Game.nba_game_id.in_(game_ids)).all()}

    now_et = datetime.now(NBA_TZ)
    for item in bet_data.items:
        game = games.get(item.game_id) if item.game_id else None
        if game_has_started(game, parse_game_date(item.game_date), now_et):
            raise ServiceError(f"O jogo de {item.player_name} já começou — não é possível apostar", 400)

    # 2. Odds totais (parlay: multiplicar odds)
    total_odds = 1.0
    for item in bet_data.items:
        total_odds *= item.odds
    total_odds = round(total_odds, 4)
    potential_payout = round(bet_data.wager * total_odds, 2)

    # 3. Bloquear a carteira (SELECT ... FOR UPDATE) para evitar apostas em simultâneo
    #    gastarem o mesmo saldo. Tudo é gravado numa única transação.
    wallet = (
        db.query(Wallet)
        .filter(Wallet.user_id == user.id)
        .with_for_update()
        .first()
    )
    if not wallet:
        raise ServiceError("Wallet not found", 404)

    if wallet.balance < bet_data.wager:
        db.rollback()
        raise ServiceError("Insufficient funds", 400)

    try:
        new_bet = Bet(
            user_id=user.id,
            wager_amount=bet_data.wager,
            total_odds=total_odds,
            potential_payout=potential_payout,
            status="PENDING",
        )
        db.add(new_bet)
        db.flush()  # obtém new_bet.id sem fazer commit

        for item in bet_data.items:
            db.add(BetItem(
                bet_id=new_bet.id,
                player_id=item.player_id,
                player_name=item.player_name,
                stat_key=item.stat_key,
                stat_label=item.stat_label,
                line=item.line,
                selection=item.selection,
                odds=item.odds,
                game_date=parse_game_date(item.game_date),
                opponent_team_id=item.opponent_team_id,
                opponent_team_name=item.opponent_team_name,
                game_id=item.game_id,
            ))

        wallet.balance = round(wallet.balance - bet_data.wager, 2)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Erro ao registar aposta do user %s", user.id)
        raise ServiceError("Erro ao registar a aposta", 500) from None

    return {"message": "Bet placed successfully", "new_balance": wallet.balance, "bet_id": new_bet.id}


def _game_context(game, player) -> dict:
    """Hora do jogo e se o jogador joga em casa (para a imagem de partilha)."""
    if game is None or game.game_date is None:
        return {"game_time": None, "is_home": None}
    is_home = None
    if player is not None and player.team_id:
        is_home = game.home_team_id == player.team_id
    return {"game_time": game.game_date.isoformat(), "is_home": is_home}


def bet_history(db: Session, user: User) -> list:
    from sqlalchemy.orm import joinedload

    bets = (
        db.query(Bet)
        .filter(Bet.user_id == user.id)
        .options(joinedload(Bet.items))
        .order_by(Bet.created_at.desc())
        .all()
    )

    if not bets:
        return []

    # Bulk-fetch all players (with teams) and opponent teams — eliminates N+1
    all_player_ids = list({item.player_id for bet in bets for item in bet.items})
    all_opp_team_ids = list({item.opponent_team_id for bet in bets for item in bet.items if item.opponent_team_id})

    players: dict = {}
    if all_player_ids:
        players = {
            p.id: p
            for p in db.query(Player).options(joinedload(Player.team)).filter(Player.id.in_(all_player_ids)).all()
        }

    # Jogos das seleções: hora real e casa/fora
    bet_game_ids = {item.game_id for bet in bets for item in bet.items if item.game_id}
    games_by_id: dict = {}
    if bet_game_ids:
        games_by_id = {g.nba_game_id: g for g in db.query(Game).filter(Game.nba_game_id.in_(bet_game_ids)).all()}

    opp_teams: dict = {}
    if all_opp_team_ids:
        opp_teams = {t.id: t for t in db.query(Team).filter(Team.id.in_(all_opp_team_ids)).all()}

    # Bulk-fetch game logs only for items that still need opponent info
    gamelog_map: dict = {}
    items_needing_log = [
        item for bet in bets for item in bet.items
        if not item.opponent_team_name and item.game_date
    ]
    if items_needing_log:
        pids = list({item.player_id for item in items_needing_log})
        for log in db.query(PlayerGameLog).filter(PlayerGameLog.player_id.in_(pids)).all():
            if log.game_date:
                key = (log.player_id, log.game_date.date())
                gamelog_map.setdefault(key, log)

    history = []
    for bet in bets:
        items_data = []
        for item in bet.items:
            player = players.get(item.player_id)

            opponent = item.opponent_team_name
            matchup = None
            if not opponent and item.game_date:
                date_key = item.game_date.date() if hasattr(item.game_date, "date") else item.game_date
                log = gamelog_map.get((item.player_id, date_key))
                if log:
                    opponent = log.opponent_team_abbr
                    matchup = log.matchup

            opp_team = opp_teams.get(item.opponent_team_id) if item.opponent_team_id else None

            items_data.append({
                "player_id": item.player_id,
                "player_name": item.player_name,
                "player_image": player.image if player else None,
                "team_abbr": player.team.name if player and player.team else "N/A",
                "team_image": player.team.image if player and player.team else None,
                "opponent": opponent or "N/A",
                "opponent_image": opp_team.image if opp_team else None,
                "matchup": matchup,
                "stat_key": item.stat_key,
                "stat": item.stat_label,
                "line": item.line,
                "selection": item.selection,
                "odds": item.odds,
                "result": item.result,
                "game_date": item.game_date.isoformat() if item.game_date else None,
                "game_id": item.game_id,
                **_game_context(games_by_id.get(item.game_id), player),
            })

        history.append({
            "id": bet.id,
            "wager": bet.wager_amount,
            "odds": bet.total_odds,
            "payout": bet.potential_payout,
            "status": bet.status,
            "created_at": bet.created_at,
            "items": items_data,
        })
    return history


def cancel_bet(db: Session, user: User, bet_id: int) -> dict:
    """Cancela uma aposta PENDING do próprio utilizador e devolve o valor.

    Só é possível antes de qualquer um dos jogos da aposta começar.
    """
    bet = db.query(Bet).filter(Bet.id == bet_id, Bet.user_id == user.id).first()
    if not bet:
        raise ServiceError("Bet not found", 404)
    if bet.status != "PENDING":
        raise ServiceError(f"Cannot cancel a bet with status {bet.status}", 400)

    game_ids = {item.game_id for item in bet.items if item.game_id}
    games = {g.nba_game_id: g for g in db.query(Game).filter(Game.nba_game_id.in_(game_ids)).all()} if game_ids else {}
    now_et = datetime.now(NBA_TZ)
    for item in bet.items:
        game = games.get(item.game_id) if item.game_id else None
        if game_has_started(game, item.game_date, now_et):
            raise ServiceError("Não é possível cancelar: um dos jogos já começou", 400)

    # Refund wager
    wallet = db.query(Wallet).filter(Wallet.user_id == bet.user_id).first()
    if wallet:
        wallet.balance += bet.wager_amount

    bet.status = "CANCELLED"
    db.commit()

    return {
        "message": "Bet cancelled",
        "bet_id": bet.id,
        "refunded": bet.wager_amount,
        "new_balance": wallet.balance if wallet else None,
    }


def live_stats(player_ids: str, game_ids: str) -> dict:
    """Stats ao vivo (boxscore em cache) dos jogadores pedidos."""
    try:
        pid_set = {int(p) for p in player_ids.split(",") if p.strip()}
    except ValueError:
        raise ServiceError("player_ids inválidos", 400) from None
    gid_list = [g.strip() for g in game_ids.split(",") if g.strip()]
    if any(not nba_live.is_valid_game_id(g) for g in gid_list):
        raise ServiceError("game_ids inválidos", 400)
    if len(set(gid_list)) > MAX_LIVE_GAMES or len(pid_set) > MAX_LIVE_PLAYERS:
        raise ServiceError("Demasiados jogos ou jogadores no pedido", 400)

    result: dict = {}

    for gid in set(gid_list):
        try:
            data = nba_live.get_boxscore(gid)  # cache Redis
            game_info = data.get("game", {})
            game_status = game_info.get("gameStatus", 1)

            for team_key in ("homeTeam", "awayTeam"):
                team_data = game_info.get(team_key, {})
                for p in team_data.get("players", []):
                    person_id = p.get("personId")
                    if person_id in pid_set:
                        stats = p.get("statistics", {})
                        result[str(person_id)] = {
                            **extract_live_stats(stats),
                            "game_id": gid,
                            "game_status": game_status,
                            "period": game_info.get("period", 0),
                            "clock": game_info.get("gameClock", ""),
                            "player_name": f"{p.get('firstName', '')} {p.get('familyName', '')}".strip(),
                        }
        except ValueError as e:
            # NBA Live API returns empty body for games not yet started — not a real error
            logger.debug("Boxscore not available for game %s (not started?): %s", gid, e)
            continue
        except Exception as e:
            logger.warning("Failed to fetch boxscore for game %s: %s", gid, e)
            continue

    return result
