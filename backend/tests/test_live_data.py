import pytest

from clients import nba_live


@pytest.fixture
def contador(monkeypatch):
    """Simula a NBA e conta as chamadas."""
    calls = {"scoreboard": 0, "boxscore": 0}

    def scoreboard():
        calls["scoreboard"] += 1
        return {"scoreboard": {"games": [{
            "gameId": "0022600001", "gameStatus": 2, "period": 3, "gameClock": "PT05M12.00S",
            "homeTeam": {"teamCity": "Los Angeles", "teamName": "Lakers", "teamTricode": "LAL", "score": 70},
            "awayTeam": {"teamCity": "Boston", "teamName": "Celtics", "teamTricode": "BOS", "score": 68},
        }]}}

    def boxscore(game_id):
        calls["boxscore"] += 1
        if game_id == "0022600009":
            return dict(nba_live._UNAVAILABLE)
        return {"game": {"gameStatus": 2, "period": 3, "gameClock": "PT05M12.00S", "homeTeam": {"players": [
            {"personId": 2544, "firstName": "LeBron", "familyName": "James",
             "statistics": {"points": 22, "reboundsTotal": 5, "assists": 6, "minutesCalculated": "PT28M00.00S"}},
        ]}, "awayTeam": {"players": []}}}

    monkeypatch.setattr(nba_live, "_fetch_scoreboard", scoreboard)
    monkeypatch.setattr(nba_live, "_fetch_boxscore", boxscore)
    return calls


def test_placar_vem_da_cache(client, db, contador):
    for _ in range(5):
        r = client.get("/live-scoreboard")
        assert r.status_code == 200
    assert r.json()["games"][0]["status"] == "Q3 05:12"
    assert contador["scoreboard"] == 1  # 5 pedidos, 1 chamada à NBA


def test_jogo_por_comecar_fica_em_cache(contador):
    for _ in range(3):
        with pytest.raises(nba_live.LiveDataUnavailable):
            nba_live.get_boxscore("0022600009")
    assert contador["boxscore"] == 1


def test_live_stats_usa_cache(client, contador):
    for _ in range(3):
        r = client.get("/bets/live-stats", params={"player_ids": "2544", "game_ids": "0022600001"})
        assert r.status_code == 200
    assert r.json()["2544"]["pts"] == 22
    assert contador["boxscore"] == 1


@pytest.mark.parametrize("params", [
    {"player_ids": "2544", "game_ids": "abc"},
    {"player_ids": "x", "game_ids": "0022600001"},
    {"player_ids": "2544", "game_ids": ",".join(f"00226{i:05d}" for i in range(20))},
])
def test_live_stats_valida_input(client, contador, params):
    assert client.get("/bets/live-stats", params=params).status_code == 400
    assert contador["boxscore"] == 0


def test_worker_aquece_jogos_a_decorrer(contador):
    import worker
    worker.refresh_live_games()
    assert contador == {"scoreboard": 1, "boxscore": 1}
    # a partir daqui os pedidos não vão à NBA
    nba_live.get_scoreboard()
    nba_live.get_boxscore("0022600001")
    assert contador == {"scoreboard": 1, "boxscore": 1}
