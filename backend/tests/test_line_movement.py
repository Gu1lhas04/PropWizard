"""Movimento das linhas (services/line_movement.py)."""
from datetime import datetime, timedelta, timezone

import models
from services.line_movement import line_histories, summarize

NOW = datetime(2026, 12, 2, 20, 0, tzinfo=timezone.utc)


def _h(db, at, line, over=1.9, under=1.9, market="player_points", pid=10):
    db.add(models.PropLineHistory(player_name="Donovan Mitchell", player_id=pid, market_key=market,
                                  line=line, over_odds=over, under_odds=under, captured_at=at))


def _setup(db):
    db.add(models.Player(id=10, name="Donovan Mitchell"))
    # último jogo a 30/11 (ET): o mercado do próximo abre a 1/12 às 06:00 ET (11:00 UTC)
    db.add(models.PlayerGameLog(player_id=10, game_id="G1", game_date=datetime(2026, 11, 30)))
    _h(db, datetime(2026, 11, 30, 15, 0, tzinfo=timezone.utc), 30.5)   # jogo anterior: fora
    _h(db, datetime(2026, 12, 1, 14, 0, tzinfo=timezone.utc), 26.5, 1.87, 1.90)
    _h(db, datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc), 26.5, 1.80, 1.98)
    _h(db, datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc), 27.5, 1.90, 1.88)
    _h(db, datetime(2026, 12, 1, 14, 0, tzinfo=timezone.utc), 5.5, market="player_assists")
    db.commit()


def test_so_o_mercado_do_proximo_jogo(db):
    _setup(db)
    hist = line_histories(db, {10}, now=NOW)

    assert [p["line"] for p in hist[(10, "player_points")]] == [26.5, 26.5, 27.5]
    assert len(hist[(10, "player_assists")]) == 1


def test_resumo_abertura_vs_agora(db):
    _setup(db)
    hist = line_histories(db, {10}, now=NOW)

    move = summarize(hist[(10, "player_points")])
    assert move["open_line"] == 26.5 and move["open_over_odds"] == 1.87
    assert move["line_change"] == 1.0 and move["changes"] == 2
    # um único registo: a linha ainda não mexeu
    assert summarize(hist[(10, "player_assists")]) is None


def test_sem_jogos_usa_os_ultimos_dias(db):
    db.add(models.Player(id=10, name="Donovan Mitchell"))
    _h(db, datetime(2026, 11, 20, tzinfo=timezone.utc), 20.5)         # há 12 dias: fora
    _h(db, datetime(2026, 12, 1, tzinfo=timezone.utc), 21.5)
    db.commit()

    assert [p["line"] for p in line_histories(db, {10}, now=NOW)[(10, "player_points")]] == [21.5]


def test_endpoints_trazem_o_movimento(client, db, make_user, login):
    db.add(models.Player(id=10, name="Donovan Mitchell"))
    db.add(models.PlayerProp(player_name="Donovan Mitchell", player_id=10, market_key="player_points",
                             line=27.5, over_odds=1.9, under_odds=1.88))
    now = datetime.now(timezone.utc)
    _h(db, now.replace(microsecond=0) - timedelta(hours=5), 26.5)
    _h(db, now.replace(microsecond=0) - timedelta(hours=1), 27.5, 1.9, 1.88)
    db.commit()

    login(make_user(tier="premium"))
    props = client.get("/props/analysis").json()
    assert props[0]["movement"]["line_change"] == 1.0

    line = client.get("/stats/player/10/history").json()["prop_lines"]["player_points"]
    assert line["movement"]["open_line"] == 26.5
    assert [p["line"] for p in line["history"]] == [26.5, 27.5]
