"""Histórico de linhas das props e de estados dos jogadores."""
import models
from services.history_tracking import record_player_statuses, record_prop_lines


def _prop(db, line=24.5, over=1.9, under=1.9):
    prop = db.query(models.PlayerProp).filter_by(player_name="LeBron James", market_key="player_points").first()
    if prop is None:
        prop = models.PlayerProp(player_name="LeBron James", player_id=2544, market_key="player_points")
        db.add(prop)
    prop.line, prop.over_odds, prop.under_odds = line, over, under
    db.commit()


def test_linhas_so_gravam_quando_mudam(db, player):
    _prop(db)
    assert record_prop_lines(db) == 1
    assert record_prop_lines(db) == 0            # nada mudou
    _prop(db, line=26.5)                         # a linha mexeu
    assert record_prop_lines(db) == 1
    _prop(db, line=26.5, over=1.8)               # só as odds mexeram
    assert record_prop_lines(db) == 1
    history = db.query(models.PropLineHistory).order_by(models.PropLineHistory.id).all()
    assert [(h.line, h.over_odds) for h in history] == [(24.5, 1.9), (26.5, 1.9), (26.5, 1.8)]
    assert history[0].player_id == 2544


def _lineups(davis_status, pct):
    return {"games": [{
        "away_team": "BOS", "home_team": "LAL",
        "away_players": [{"name": "Jayson Tatum", "status": "confirmed", "play_percentage": 100, "is_starter": True}],
        "home_players": [
            {"name": "LeBron James", "status": "confirmed", "play_percentage": 100, "is_starter": True},
            {"name": "Anthony Davis", "status": davis_status, "play_percentage": pct, "is_starter": False},
        ],
    }]}


def test_estados_so_gravam_quando_mudam(db, player):
    assert record_player_statuses(db, _lineups("questionable", 50), "2026-12-01") == 3
    assert record_player_statuses(db, _lineups("questionable", 50), "2026-12-01") == 0
    assert record_player_statuses(db, _lineups("out", 0), "2026-12-01") == 1   # Davis passou a OUT
    davis = (db.query(models.PlayerStatusHistory).filter_by(player_name="Anthony Davis")
             .order_by(models.PlayerStatusHistory.id).all())
    assert [d.status for d in davis] == ["questionable", "out"]
    lebron = db.query(models.PlayerStatusHistory).filter_by(player_name="LeBron James").one()
    assert lebron.player_id == 2544 and lebron.team == "LAL"


def test_novo_dia_comeca_do_zero(db, player):
    record_player_statuses(db, _lineups("out", 0), "2026-12-01")
    assert record_player_statuses(db, _lineups("out", 0), "2026-12-02") == 3


def test_worker_track_injuries(db, player, monkeypatch):
    import worker
    import services.lineups_scraper as ls
    calls = []

    def fake_scrape(date_str=None, force=False):
        calls.append(force)
        return _lineups("out", 0)

    monkeypatch.setattr(ls, "scrape_nba_lineups", fake_scrape)
    worker.track_injuries()
    assert calls == [True]                       # ignora a cache: vai já à Rotowire
    assert db.query(models.PlayerStatusHistory).count() == 3


def test_admin_history(client, db, player):
    _prop(db)
    record_prop_lines(db)
    record_player_statuses(db, _lineups("out", 0))
    assert client.get("/admin/history").status_code == 403
    r = client.get("/admin/history", headers={"X-Admin-Key": "test-admin-key"}).json()
    assert r["prop_lines"]["total"] == 1
    assert r["player_statuses"]["total"] == 3
    assert r["outs_today"] == 1
