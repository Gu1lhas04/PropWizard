"""Risco de goleada aplicado às props (services/blowout_props.py)."""
from datetime import datetime

import models
from services.blowout_props import BlowoutLookup

LAL, BOS = 1, 2


def _epoca(db):
    db.add_all([models.Team(id=LAL, name="Los Angeles Lakers"), models.Team(id=BOS, name="Boston Celtics")])
    db.add_all([models.Player(id=10, name="Titular", team_id=LAL), models.Player(id=11, name="Suplente", team_id=LAL)])
    # 4 jogos acabados: 2 goleadas (margem >= 15) e 2 equilibrados
    scores = [(130, 100), (125, 105), (110, 108), (101, 104)]
    for i, (hs, vs) in enumerate(scores):
        gid = f"G{i}"
        db.add(models.Game(id=i + 1, nba_game_id=gid, game_date=datetime(2026, 11, 1 + i), status="Final",
                           home_team_id=LAL, visitor_team_id=BOS, home_score=hs, visitor_score=vs))
        blowout = abs(hs - vs) >= 15
        db.add(models.PlayerGameLog(player_id=10, game_id=gid, game_date=datetime(2026, 11, 1 + i),
                                    min=26.0 if blowout else 36.0, pts=20))
        db.add(models.PlayerGameLog(player_id=11, game_id=gid, game_date=datetime(2026, 11, 1 + i),
                                    min=22.0 if blowout else 12.0, pts=6))
    nxt = models.Game(id=99, nba_game_id="NEXT", game_date=datetime(2099, 1, 1), status="8:00 pm ET",
                      home_team_id=LAL, visitor_team_id=BOS)
    db.add(nxt)
    db.commit()
    return nxt


def test_minutos_em_goleadas_vs_normais(db):
    nxt = _epoca(db)
    lookup = BlowoutLookup(db, {10, 11})

    titular = lookup.for_player(10, nxt)
    suplente = lookup.for_player(11, nxt)

    assert (titular["minutes_normal"], titular["minutes_blowout"], titular["blowout_games"]) == (36.0, 26.0, 2)
    assert (suplente["minutes_normal"], suplente["minutes_blowout"]) == (12.0, 22.0)
    assert titular["risk_label"] in {"BAIXO", "MÉDIO", "ALTO"}
    assert 0 <= titular["risk_pct"] <= 100


def test_sem_proximo_jogo_ou_poucas_goleadas(db):
    nxt = _epoca(db)
    db.query(models.PlayerGameLog).filter(models.PlayerGameLog.game_id == "G0").delete()
    db.commit()
    lookup = BlowoutLookup(db, {10})

    assert lookup.for_player(10, None) is None
    # só 1 goleada: não compara os minutos
    info = lookup.for_player(10, nxt)
    assert info["minutes_blowout"] is None and info["blowout_games"] == 1


def test_analysis_traz_o_risco_de_goleada(client, db, make_user, login):
    _epoca(db)
    db.add(models.PlayerProp(player_name="Titular", player_id=10, market_key="player_points",
                             line=19.5, over_odds=1.9, under_odds=1.9))
    db.commit()

    login(make_user(tier="premium"))
    prop = client.get("/props/analysis").json()[0]
    assert prop["blowout"]["minutes_blowout"] == 26.0
    assert prop["blowout"]["risk_label"] in {"BAIXO", "MÉDIO", "ALTO"}
