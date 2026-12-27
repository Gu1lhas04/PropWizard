"""Historial das recomendações (services/picks.py)."""
from datetime import datetime, timedelta, timezone

import models
from services import picks

NOW = datetime(2026, 12, 1, 18, 0, tzinfo=timezone.utc)
LAL = 1


class _Today(datetime):
    """A análise procura jogos a partir de hoje: fixar "hoje" no dia dos jogos de teste."""
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 12, 1, tzinfo=tz)


def _freeze_today(monkeypatch):
    monkeypatch.setattr("routers.props.datetime", _Today)


def _setup(db, points=(30,) * 10, rebounds=(5,) * 10, game_time=NOW + timedelta(hours=6)):
    db.add_all([models.Team(id=LAL, name="Los Angeles Lakers"), models.Team(id=2, name="Boston Celtics")])
    db.add(models.Player(id=10, name="LeBron James", team_id=LAL))
    for i, (p, r) in enumerate(zip(points, rebounds)):
        db.add(models.PlayerGameLog(player_id=10, game_id=f"OLD{i}", game_date=datetime(2026, 11, 1 + i),
                                    pts=p, reb=r, min=34))
    db.add(models.Game(id=1, nba_game_id="NEXT", game_date=game_time, status="8:00 pm ET",
                       home_team_id=LAL, visitor_team_id=2))
    db.add_all([
        models.PlayerProp(player_name="LeBron James", player_id=10, market_key="player_points",
                          line=24.5, over_odds=1.9, under_odds=1.9, over_book="Leon"),
        models.PlayerProp(player_name="LeBron James", player_id=10, market_key="player_rebounds",
                          line=7.5, over_odds=1.8, under_odds=2.0, under_book="22Bet"),
    ])
    db.commit()


def test_guarda_as_recomendacoes_uma_vez(db, monkeypatch):
    _freeze_today(monkeypatch)
    _setup(db, points=(30,) * 8 + (20, 20), rebounds=(5,) * 10)

    assert picks.snapshot_picks(db, now=NOW) == 2
    rows = {p.market_key: p for p in db.query(models.PropPick)}
    assert (rows["player_points"].side, rows["player_points"].hit_rate) == ("OVER", 0.8)
    assert (rows["player_rebounds"].side, rows["player_rebounds"].odds, rows["player_rebounds"].book) == ("UNDER", 2.0, "22Bet")

    # outra vez: não duplica, mesmo que a linha tenha mudado
    db.query(models.PlayerProp).filter_by(market_key="player_points").update({"line": 26.5})
    db.commit()
    from cache import cache_delete_pattern
    cache_delete_pattern("analysis:*")
    assert picks.snapshot_picks(db, now=NOW) == 0
    assert db.query(models.PropPick).filter_by(market_key="player_points").one().line == 24.5


def test_nao_guarda_abaixo_de_80_ou_jogo_ja_comecado(db, monkeypatch):
    _freeze_today(monkeypatch)
    _setup(db, points=(30,) * 7 + (20, 20, 20), rebounds=(5,) * 10)
    assert picks.snapshot_picks(db, now=NOW) == 2
    rows = {p.market_key: p for p in db.query(models.PropPick)}
    # ressaltos: 100% under → recomendação pelos 80%+
    assert rows["player_rebounds"].hit_pick
    # pontos: só 70% de acerto, mas a projeção (~27) está acima da linha 24.5 → entra pelo +EV
    pts = rows["player_points"]
    assert not pts.hit_pick and pts.side == "OVER" and pts.ev >= picks.MIN_EV
    assert pts.projection > 24.5 and 0.5 < pts.p_win < 1
    db.query(models.PropPick).delete()
    db.commit()
    assert picks.snapshot_picks(db, now=NOW + timedelta(hours=7)) == 0  # o jogo já começou


def _pick(db, market="player_points", line=24.5, side="OVER", odds=1.9, game_id="G1",
          game_time=NOW - timedelta(days=1)):
    pick = models.PropPick(game_id=game_id, game_time=game_time, player_id=10, player_name="LeBron James",
                           market_key=market, stat_label="PTS", line=line, side=side, hit_rate=0.9, odds=odds)
    db.add(pick)
    db.commit()
    return pick


def test_corrige_depois_do_jogo(db):
    db.add(models.Player(id=10, name="LeBron James"))
    db.add(models.Game(id=1, nba_game_id="G1", game_date=NOW - timedelta(days=1), status="Final"))
    db.add(models.Game(id=2, nba_game_id="G2", game_date=NOW - timedelta(hours=3), status="Final"))
    db.add(models.Game(id=3, nba_game_id="G3", game_date=NOW - timedelta(days=3), status="Final"))
    db.add(models.Game(id=4, nba_game_id="G4", game_date=NOW + timedelta(hours=3), status="8:00 pm ET"))
    db.add(models.PlayerGameLog(player_id=10, game_id="G1", game_date=NOW, pts=28, reb=7, min=35))
    db.commit()
    over = _pick(db)                                              # 28 > 24.5 → ganha
    under = _pick(db, market="player_rebounds", line=7.5, side="UNDER")   # 7 < 7.5 → ganha
    push = _pick(db, market="player_assists", line=7.0)            # sem coluna ast no log → VOID
    sem_log_recente = _pick(db, game_id="G2")                      # acabou há 3h: espera
    dnp = _pick(db, game_id="G3")                                  # acabou há 3 dias sem log: não jogou
    futuro = _pick(db, game_id="G4")

    assert picks.grade_picks(db, now=NOW) == 4
    assert (over.result, over.actual) == ("WON", 28.0)
    assert under.result == "WON"
    assert push.result == "VOID"
    assert sem_log_recente.result is None and futuro.result is None
    assert dnp.result == "VOID"


def test_historial(client, db, make_user, login):
    db.add(models.Player(id=10, name="LeBron James"))
    db.commit()
    for result, odds in [("WON", 2.0), ("WON", 1.9), ("LOST", 1.8), ("VOID", 1.9)]:
        p = _pick(db, odds=odds, game_id=f"G{result}{odds}")
        p.result = result
    old = _pick(db, game_id="OLD", game_time=datetime.now(timezone.utc) - timedelta(days=40))
    old.result = "LOST"
    _pick(db, game_id="PENDING", game_time=datetime.now(timezone.utc) + timedelta(hours=2))
    for p in db.query(models.PropPick).filter(models.PropPick.game_id.startswith("G")):
        p.game_time = datetime.now(timezone.utc) - timedelta(days=1)
    db.commit()

    assert client.get("/props/record").status_code == 401
    login(make_user())
    month = client.get("/props/record?period=30d").json()
    s = month["summary"]
    assert (s["picks"], s["won"], s["hit_rate"]) == (3, 2, 0.667)
    assert s["units"] == round(1.0 + 0.9 - 1.0, 2) and s["roi"] == 30.0
    assert month["pending"] == 1
    assert {r["result"] for r in month["recent"]} == {"WON", "LOST", "VOID"}   # pendentes não aparecem
    assert month["by_side"][0]["key"] == "OVER"

    assert client.get("/props/record?period=all").json()["summary"]["picks"] == 4


def test_historial_compara_os_criterios(client, db, make_user, login):
    db.add(models.Player(id=10, name="LeBron James"))
    db.commit()
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    for i, (hit_pick, ev, result) in enumerate([
        (True, None, "WON"), (True, 0.01, "LOST"),      # só 80%+
        (False, 0.08, "WON"), (False, 0.05, "WON"),     # só +EV
        (True, 0.10, "LOST"),                           # os dois
    ]):
        p = _pick(db, game_id=f"C{i}", game_time=yesterday)
        p.hit_pick, p.ev, p.result = hit_pick, ev, result
    db.commit()
    login(make_user())

    hit = client.get("/props/record?kind=hit").json()
    assert hit["summary"]["picks"] == 3 and hit["kind"] == "hit"
    ev = client.get("/props/record?kind=ev").json()
    assert (ev["summary"]["picks"], ev["summary"]["won"]) == (3, 2)
    assert client.get("/props/record?kind=all").json()["summary"]["picks"] == 5
    crit = {g["key"]: (g["won"], g["picks"]) for g in hit["by_criteria"]}
    assert crit == {"80%+ acerto": (1, 2), "+EV": (2, 2), "80%+ e +EV": (0, 1)}
    assert client.get("/props/record?kind=xx").status_code == 422
