from datetime import datetime, timezone

import models
from services.nba_schedule import sync_tipoff_times


def _cdn(*games):
    return {"leagueSchedule": {"gameDates": [{"games": [
        {"gameId": gid, "gameDateTimeUTC": when} for gid, when in games
    ]}]}}


def test_acerta_hora_de_jogos_guardados_a_meia_noite(db):
    """IND@CHI foi a 29/11 à 01:00 em Lisboa, mas a carga inicial guardou 28/11 05:00 UTC."""
    db.add(models.Team(id=1, name="A"))
    db.add(models.Team(id=2, name="B"))
    db.add(models.Game(nba_game_id="0022600299", game_date=datetime(2026, 11, 28, 5, tzinfo=timezone.utc),
                       status="Final", home_team_id=1, visitor_team_id=2))
    db.add(models.Game(nba_game_id="0022600305", game_date=datetime(2026, 11, 29, 20, 30, tzinfo=timezone.utc),
                       status="3:30 pm ET", home_team_id=1, visitor_team_id=2))
    db.commit()

    changed = sync_tipoff_times(db, _cdn(("0022600299", "2026-11-29T01:00:00Z"),
                                         ("0022600305", "2026-11-29T20:30:00Z"),
                                         ("0022600999", "2026-12-01T00:00:00Z")))
    assert changed == 1

    game = db.query(models.Game).filter_by(nba_game_id="0022600299").one()
    db.refresh(game)
    stored = game.game_date if game.game_date.tzinfo else game.game_date.replace(tzinfo=timezone.utc)
    assert stored == datetime(2026, 11, 29, 1, tzinfo=timezone.utc)


def test_jogo_depois_da_meia_noite_aparece_no_dia_certo(client, db):
    db.add(models.Team(id=1, name="A"))
    db.add(models.Team(id=2, name="B"))
    db.add(models.Game(nba_game_id="0022600299", game_date=datetime(2026, 11, 28, 5, tzinfo=timezone.utc),
                       status="Final", home_team_id=1, visitor_team_id=2, home_score=100, visitor_score=90))
    db.commit()
    sync_tipoff_times(db, _cdn(("0022600299", "2026-11-29T01:00:00Z")))

    dia_28 = [g["nba_game_id"] for g in client.get("/games/?date_str=2026-11-28").json()]
    dia_29 = [g["nba_game_id"] for g in client.get("/games/?date_str=2026-11-29").json()]
    assert "0022600299" not in dia_28
    assert "0022600299" in dia_29
