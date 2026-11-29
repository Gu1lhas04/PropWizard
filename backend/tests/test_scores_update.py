from datetime import datetime, timedelta

import models
from services import nba_schedule


def _cdn(game_id, home, away):
    return {"leagueSchedule": {"gameDates": [{"games": [{
        "gameId": game_id, "gameStatus": 3, "gameStatusText": "Final",
        "homeTeam": {"score": home}, "awayTeam": {"score": away},
    }]}]}}


def test_preenche_jogos_final_sem_resultado(db, monkeypatch):
    """A carga inicial marca jogos como 'Final' sem resultado; o job tem de os preencher."""
    db.add(models.Team(id=1, name="A"))
    db.add(models.Team(id=2, name="B"))
    db.add(models.Game(nba_game_id="0022600001", game_date=datetime.now() - timedelta(days=3),
                       status="Final", home_team_id=1, visitor_team_id=2))
    db.commit()
    monkeypatch.setattr(nba_schedule, "fetch_cdn_schedule", lambda: _cdn("0022600001", 110, 99))
    monkeypatch.setattr("database.SessionLocal", lambda: db)
    monkeypatch.setattr(db, "close", lambda: None)

    nba_schedule.run_scores_update_job()

    game = db.query(models.Game).filter_by(nba_game_id="0022600001").one()
    db.refresh(game)
    assert (game.home_score, game.visitor_score) == (110, 99)
