"""Efeito dominó: quando a estrela não joga, quanto mudam os colegas."""
from datetime import datetime

import pytest

import models
from services.player_analysis import domino_effect

LAL, GSW = 1610612747, 1610612744
STAR, T1, T2 = 1, 2, 3   # estrela, colega de sempre, colega trocado (vinha dos Warriors)


@pytest.fixture
def equipa(db, monkeypatch):
    monkeypatch.setenv("NBA_SEASON", "2025-26")
    db.add(models.Team(id=LAL, name="Los Angeles Lakers"))
    db.add(models.Team(id=GSW, name="Golden State Warriors"))
    db.add(models.Player(id=STAR, name="Estrela", team_id=LAL, position="F"))
    db.add(models.Player(id=T1, name="Colega Um", team_id=LAL, position="F"))
    db.add(models.Player(id=T2, name="Colega Trocado", team_id=LAL, position="G"))
    db.flush()

    def game(gid, date):
        db.add(models.Game(nba_game_id=gid, game_date=date, status="Final",
                           home_team_id=LAL, visitor_team_id=GSW, home_score=110, visitor_score=100))

    def log(pid, gid, date, minutes, pts, opp="GSW"):
        db.add(models.PlayerGameLog(player_id=pid, game_id=gid, game_date=date, min=minutes, pts=pts,
                                    ast=3, reb=5, fga=10, stl=1, blk=0, tov=1, fg3m=1,
                                    pts_ast=pts + 3, pts_reb=pts + 5, ast_reb=8, pts_ast_reb=pts + 8,
                                    opponent_team_abbr=opp))

    # Época 2025-26: 8 jogos; a estrela joga os 4 primeiros e falha os 4 últimos
    for i in range(8):
        gid, date = f"G{i}", datetime(2025, 11, 1 + i)
        game(gid, date)
        if i < 4:
            log(STAR, gid, date, 35, 30)
            log(T1, gid, date, 30, 15)                  # com a estrela: 30 min
        else:
            log(T1, gid, date, 36, 21)                  # sem a estrela: 36 min
            log(T2, gid, date, 25, 12)                  # já nos Lakers
        if i < 2:
            log(T2, gid, date, 20, 8, opp="LAL")        # ainda nos Warriors, CONTRA os Lakers

    # Época passada: a estrela falhou um jogo em que o T1 fez 48 min — não pode contar
    game("P1", datetime(2025, 3, 10))
    log(T1, "P1", datetime(2025, 3, 10), 48, 40)
    db.commit()
    return db


def _tm(result, pid):
    return next((t for t in result["teammates"] if t["id"] == pid), None)


def test_amostra_conta_so_jogos_da_equipa_nesta_epoca(equipa):
    r = domino_effect(equipa, STAR)
    assert r["sample_size"] == {"games_with": 4, "games_without": 4}


def test_epoca_passada_nao_conta(equipa):
    t1 = _tm(domino_effect(equipa, STAR), T1)
    assert t1["games_with"] == 4 and t1["games_without"] == 4
    assert t1["without_star"]["min"] == 36.0      # sem o jogo de 48 min da época passada
    assert t1["delta"]["min"] == 6.0


def test_jogos_contra_a_equipa_nao_contam(equipa):
    # O T2 nunca jogou COM a estrela (os 2 jogos "com" foram pelos Warriors, contra ela)
    assert _tm(domino_effect(equipa, STAR), T2) is None


def test_next_man_up(equipa):
    t1 = _tm(domino_effect(equipa, STAR), T1)
    assert t1["is_next_man_up"] is True           # mesma posição e mais minutos
