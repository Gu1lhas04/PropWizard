from datetime import datetime

import pytest

import models
from services.bet_grading import grade_pending_bets

GAME = "0022600001"


@pytest.fixture(autouse=True)
def sem_nba(monkeypatch):
    """A avaliação nunca deve ir à API da NBA nos testes."""
    from nba_api.live.nba.endpoints import boxscore

    def _boom(*a, **kw):
        raise RuntimeError("sem rede nos testes")

    monkeypatch.setattr(boxscore, "BoxScore", _boom)


def _gamelog(db, player_id, pts=30, reb=8, ast=7, minutes=36.0, game_id=GAME):
    db.add(models.PlayerGameLog(
        player_id=player_id, game_id=game_id, game_date=datetime(2026, 11, 28),
        pts=pts, reb=reb, ast=ast, stl=1, blk=1, tov=2, min=minutes, fg3m=3,
        pts_ast=pts + ast, pts_reb=pts + reb, ast_reb=ast + reb, pts_ast_reb=pts + ast + reb,
    ))


def _bet(db, user, legs, wager=100.0):
    odds = 1.0
    for leg in legs:
        odds *= leg.get("odds", 2.0)
    bet = models.Bet(user_id=user.id, wager_amount=wager, total_odds=odds,
                     potential_payout=wager * odds, status="PENDING")
    db.add(bet)
    db.flush()
    for leg in legs:
        db.add(models.BetItem(
            bet_id=bet.id, player_id=leg.get("player_id", 2544), player_name="X",
            stat_key=leg.get("stat_key", "player_points"), stat_label="PTS",
            line=leg["line"], selection=leg["selection"], odds=leg.get("odds", 2.0),
            game_id=leg.get("game_id", GAME),
        ))
    db.commit()
    return bet


def _balance(db, user):
    w = db.query(models.Wallet).filter_by(user_id=user.id).one()
    db.refresh(w)
    return w.balance


def _status(db, bet):
    db.refresh(bet)
    return bet.status


def test_over_ganha_e_paga(db, make_user, player):
    user = make_user(balance=0)
    _gamelog(db, 2544, pts=30)
    bet = _bet(db, user, [{"line": 24.5, "selection": "OVER"}])
    grade_pending_bets(db)
    assert _status(db, bet) == "WON"
    assert _balance(db, user) == pytest.approx(200.0)


def test_under_perde(db, make_user, player):
    user = make_user(balance=0)
    _gamelog(db, 2544, pts=30)
    bet = _bet(db, user, [{"line": 24.5, "selection": "UNDER"}])
    grade_pending_bets(db)
    assert _status(db, bet) == "LOST"
    assert _balance(db, user) == 0


def test_mercado_combinado(db, make_user, player):
    user = make_user(balance=0)
    _gamelog(db, 2544, pts=30, reb=8, ast=7)  # PRA = 45
    bet = _bet(db, user, [{"line": 44.5, "selection": "OVER", "stat_key": "player_points_rebounds_assists"}])
    grade_pending_bets(db)
    assert _status(db, bet) == "WON"


def test_parlay_com_uma_perna_perdida(db, make_user, player):
    user = make_user(balance=0)
    _gamelog(db, 2544, pts=30, reb=8)
    bet = _bet(db, user, [
        {"line": 24.5, "selection": "OVER"},
        {"line": 10.5, "selection": "OVER", "stat_key": "player_rebounds"},
    ])
    grade_pending_bets(db)
    assert _status(db, bet) == "LOST"
    assert _balance(db, user) == 0


def test_jogador_nao_jogou_anula_perna_e_recalcula(db, make_user, player):
    db.add(models.Player(id=201939, name="Stephen Curry"))
    user = make_user(balance=0)
    _gamelog(db, 2544, pts=30)
    _gamelog(db, 201939, pts=0, minutes=0)  # DNP
    bet = _bet(db, user, [
        {"line": 24.5, "selection": "OVER", "odds": 2.0},
        {"line": 25.5, "selection": "OVER", "odds": 3.0, "player_id": 201939},
    ])
    grade_pending_bets(db)
    assert _status(db, bet) == "WON"
    assert _balance(db, user) == pytest.approx(200.0)  # só a perna válida (odd 2.0)


def test_todas_anuladas_devolve_aposta(db, make_user, player):
    user = make_user(balance=0)
    _gamelog(db, 2544, pts=0, minutes=0)
    bet = _bet(db, user, [{"line": 24.5, "selection": "OVER"}])
    grade_pending_bets(db)
    assert _status(db, bet) == "CANCELLED"
    assert _balance(db, user) == pytest.approx(100.0)


def test_sem_gamelog_fica_pendente(db, make_user, player):
    user = make_user(balance=0)
    bet = _bet(db, user, [{"line": 24.5, "selection": "OVER"}])
    grade_pending_bets(db)
    assert _status(db, bet) == "PENDING"


def test_nao_paga_duas_vezes(db, make_user, player):
    user = make_user(balance=0)
    _gamelog(db, 2544, pts=30)
    _bet(db, user, [{"line": 24.5, "selection": "OVER"}])
    grade_pending_bets(db)
    grade_pending_bets(db)
    assert _balance(db, user) == pytest.approx(200.0)
