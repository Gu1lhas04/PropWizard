"""Testes de snapshot: as respostas dos endpoints de jogos/placar/apostas com um
conjunto de dados fixo. Servem para garantir que refactors não mudam o
comportamento. Para regenerar (só quando a mudança é intencional):

    UPDATE_SNAPSHOTS=1 pytest tests/test_snapshots.py
"""
import json
import os
import re
import sys
from datetime import datetime

import pytest

import models

SNAP_DIR = os.path.join(os.path.dirname(__file__), "snapshots")
UPDATE = os.getenv("UPDATE_SNAPSHOTS") == "1"

LAL, BOS, GSW = 1610612747, 1610612738, 1610612744
LIVE_GAME, OLD_GAME, FUTURE_GAME = "0022600010", "0022600011", "0022600012"


def _normalize(value):
    """Datas com/sem timezone variam entre SQLite e Postgres — normalizar."""
    if isinstance(value, dict):
        return {k: _normalize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalize(v) for v in value]
    if isinstance(value, str) and re.match(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", value):
        return re.sub(r"(\.\d+)?([+-]\d{2}:\d{2}|Z)?$", "", value.replace(" ", "T"))
    return value


def get_after_worker(client, url):
    """Pede, deixa o worker tratar a fila de pedidos à NBA (se houver) e volta a pedir."""
    import worker
    response = client.get(url)
    if worker.process_nba_requests():
        response = client.get(url)
    return response


def check(name, response):
    assert response.status_code == 200, response.text
    data = _normalize(response.json())
    path = os.path.join(SNAP_DIR, f"{name}.json")
    if UPDATE or not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(data, f, indent=1, ensure_ascii=False, sort_keys=True)
        return
    with open(path) as f:
        expected = json.load(f)
    assert data == expected, f"snapshot {name} mudou"


# --- respostas simuladas da NBA ---------------------------------------------

def _player(pid, first, last, starter, pts, mins="PT31M05.00S", **extra):
    return {
        "personId": pid, "firstName": first, "familyName": last, "jerseyNum": "23",
        "position": "F", "starter": "1" if starter else "0", "oncourt": "1", "played": "1",
        "status": "ACTIVE", **extra,
        "statistics": {
            "minutes": mins, "minutesCalculated": mins, "points": pts, "reboundsTotal": 7,
            "reboundsOffensive": 2, "reboundsDefensive": 5, "assists": 6, "steals": 1, "blocks": 1,
            "turnovers": 3, "foulsPersonal": 2, "fieldGoalsMade": 9, "fieldGoalsAttempted": 18,
            "fieldGoalsPercentage": 0.5, "threePointersMade": 2, "threePointersAttempted": 6,
            "threePointersPercentage": 0.333, "freeThrowsMade": 4, "freeThrowsAttempted": 5,
            "freeThrowsPercentage": 0.8,
        },
    }


BOXSCORE = {"game": {
    "gameId": LIVE_GAME, "gameStatus": 2, "gameStatusText": "Q3 5:12", "period": 3, "gameClock": "PT05M12.00S",
    "homeTeam": {"teamId": LAL, "teamCity": "Los Angeles", "teamName": "Lakers", "score": 80,
                 "players": [_player(2544, "LeBron", "James", True, 27),
                             _player(203076, "Anthony", "Davis", False, 0, mins="PT00M00.00S", played="0",
                                     notPlayingReason="INJURY", notPlayingDescription="Knee")]},
    "awayTeam": {"teamId": BOS, "teamCity": "Boston", "teamName": "Celtics", "score": 78,
                 "players": [_player(1628369, "Jayson", "Tatum", True, 25)]},
}}

PBP = {"game": {"actions": [
    {"actionNumber": 1, "period": 1, "clock": "PT11M40.00S", "actionType": "2pt", "subType": "Layup",
     "isFieldGoal": 1, "shotResult": "Made", "x": 5.1, "y": 49.2, "shotDistance": 2, "pointsTotal": 2,
     "personId": 2544, "playerName": "James", "playerNameI": "L. James", "teamId": LAL, "teamTricode": "LAL",
     "description": "James Layup", "scoreHome": "2", "scoreAway": "0",
     "assistPersonId": 203076, "assistPlayerNameInitial": "A. Davis", "assistTotal": 1},
    {"actionNumber": 2, "period": 1, "clock": "PT11M20.00S", "actionType": "3pt", "subType": "Jump Shot",
     "isFieldGoal": 1, "shotResult": "Missed", "x": 80.0, "y": 10.0, "personId": 1628369,
     "playerNameI": "J. Tatum", "teamId": BOS, "description": "MISS Tatum 3PT",
     "blockPersonId": 2544, "blockPlayerName": "James"},
    {"actionNumber": 3, "period": 1, "clock": "PT11M18.00S", "actionType": "rebound", "subType": "defensive",
     "personId": 2544, "reboundTotal": 1, "reboundDefensiveTotal": 1, "reboundOffensiveTotal": 0},
    {"actionNumber": 4, "period": 1, "clock": "PT10M50.00S", "actionType": "freethrow", "subType": "1 of 2",
     "personId": 1628369, "description": "Tatum Free Throw 1 of 2", "pointsTotal": 1},
    {"actionNumber": 5, "period": 1, "clock": "PT10M50.00S", "actionType": "freethrow", "subType": "2 of 2",
     "personId": 1628369, "description": "MISS Tatum Free Throw 2 of 2"},
    {"actionNumber": 6, "period": 2, "clock": "PT09M00.00S", "actionType": "turnover", "subType": "bad pass",
     "personId": 1628369, "turnoverTotal": 2, "stealPersonId": 2544, "stealPlayerName": "James"},
    {"actionNumber": 7, "period": 2, "clock": "PT08M00.00S", "actionType": "2pt", "isFieldGoal": 1,
     "shotResult": "Made", "x": None, "y": None, "personId": 2544},
]}}

PBP_V2 = {"resultSets": [{
    "headers": ["EVENTNUM", "EVENTMSGTYPE", "EVENTMSGACTIONTYPE", "PERIOD", "PCTIMESTRING", "HOMEDESCRIPTION",
                "VISITORDESCRIPTION", "SCORE", "PLAYER1_ID", "PLAYER1_NAME", "PLAYER1_TEAM_ID",
                "PLAYER1_TEAM_ABBREVIATION", "PLAYER2_ID", "PLAYER2_NAME", "PLAYER3_ID", "PLAYER3_NAME"],
    "rowSet": [
        [1, 1, 5, 1, "11:40", "James 3PT Jump Shot", None, "0 - 3", 2544, "LeBron James", LAL, "LAL", 203076, "Anthony Davis", None, None],
        [2, 2, 1, 1, "11:20", None, "MISS Tatum Layup", None, 1628369, "Jayson Tatum", BOS, "BOS", None, None, 2544, "LeBron James"],
        [3, 4, 0, 1, "11:18", "James REBOUND", None, None, 2544, "LeBron James", LAL, "LAL", None, None, None, None],
        [4, 3, 11, 1, "10:50", None, "MISS Tatum Free Throw 1 of 2", None, 1628369, "Jayson Tatum", BOS, "BOS", None, None, None, None],
        [5, 3, 12, 1, "10:50", None, "Tatum Free Throw 2 of 2", "1 - 3", 1628369, "Jayson Tatum", BOS, "BOS", None, None, None, None],
        [6, 5, 1, 2, "09:00", None, "Tatum Bad Pass Turnover", None, 1628369, "Jayson Tatum", BOS, "BOS", 2544, "LeBron James", None, None],
        [7, 5, 2, 2, "08:00", None, "Tatum Traveling", None, 1628369, "Jayson Tatum", BOS, "BOS", None, None, None, None],
    ],
}]}

SCOREBOARD = {"scoreboard": {"games": [
    {"gameId": LIVE_GAME, "gameStatus": 2, "period": 3, "gameClock": "PT05M12.00S", "gameTimeUTC": "2026-01-15T00:30:00Z",
     "homeTeam": {"teamCity": "Los Angeles", "teamName": "Lakers", "teamTricode": "LAL", "score": 80},
     "awayTeam": {"teamCity": "Boston", "teamName": "Celtics", "teamTricode": "BOS", "score": 78}},
    {"gameId": "0022600020", "gameStatus": 2, "period": 2, "gameClock": "PT00M00.00S",
     "homeTeam": {"teamCity": "Golden State", "teamName": "Warriors", "teamTricode": "GSW", "score": 60},
     "awayTeam": {"teamCity": "Boston", "teamName": "Celtics", "teamTricode": "BOS", "score": 55}},
    {"gameId": "0022600021", "gameStatus": 2, "period": 5, "gameClock": "PT03M01.50S",
     "homeTeam": {"teamCity": "LA", "teamName": "Lakers", "teamTricode": "LAL", "score": 110},
     "awayTeam": {"teamCity": "Golden State", "teamName": "Warriors", "teamTricode": "GSW", "score": 108}},
    {"gameId": "0022600022", "gameStatus": 3, "period": 4, "gameStatusText": "Final",
     "homeTeam": {"teamCity": "Boston", "teamName": "Celtics", "teamTricode": "BOS", "score": 101},
     "awayTeam": {"teamCity": "Los Angeles", "teamName": "Lakers", "teamTricode": "LAL", "score": 99}},
    {"gameId": "0022600023", "gameStatus": 1, "gameTimeUTC": "2026-01-16T01:00:00Z",
     "homeTeam": {"teamCity": "Golden State", "teamName": "Warriors", "teamTricode": "GSW"},
     "awayTeam": {"teamCity": "Los Angeles", "teamName": "Lakers", "teamTricode": "LAL"}},
    {"gameId": "0022600024", "gameStatus": 1, "gameStatusText": "PPD",
     "homeTeam": {"teamCity": "Toronto", "teamName": "Raptors", "teamTricode": "TOR"},
     "awayTeam": {"teamCity": "Boston", "teamName": "Celtics", "teamTricode": "BOS"}},
]}}

SCOREBOARD_V2_DATE = {"resultSets": [
    {"name": "GameHeader", "headers": ["GAME_DATE_EST", "GAME_ID", "GAME_STATUS_TEXT", "HOME_TEAM_ID", "VISITOR_TEAM_ID"],
     "rowSet": [["2026-01-05T00:00:00", "0022600005", "Final", LAL, BOS]]},
    {"name": "LineScore", "headers": ["GAME_ID", "TEAM_ID", "PTS"],
     "rowSet": [["0022600005", BOS, 101], ["0022600005", LAL, 112]]},
]}

LINEUPS = {
    "away_players": [{"name": "J. Tatum", "position": "SF"}, {"name": "Desconhecido Total", "position": "C"}],
    "home_players": [{"name": "LeBron James", "position": "SF"}, {"name": "A. Davis", "position": "PF"}],
    "status": "expected",
}


@pytest.fixture
def mundo(db, monkeypatch):
    """Equipas, jogadores, jogos, props, gamelogs e NBA simulada."""
    from nba_api.stats.endpoints import scoreboardv2

    from clients import nba_live

    teams = {LAL: ("Los Angeles Lakers", "lal.png", "West"), BOS: ("Boston Celtics", "bos.png", "East"),
             GSW: ("Golden State Warriors", "gsw.png", "West")}
    for tid, (name, img, conf) in teams.items():
        db.add(models.Team(id=tid, name=name, image=img, conference=conf))
    for pid, name, tid in [(2544, "LeBron James", LAL), (203076, "Anthony Davis", LAL),
                           (1628369, "Jayson Tatum", BOS), (1627759, "Jaylen Brown", BOS),
                           (201939, "Stephen Curry", GSW)]:
        db.add(models.Player(id=pid, name=name, team_id=tid, image=f"{pid}.png", position="F"))
    db.flush()

    # jogos terminados (head-to-head, blowout risk) — datas distintas
    finals = [
        ("0022500101", datetime(2025, 11, 1), LAL, BOS, 120, 100),
        ("0022500102", datetime(2025, 11, 8), BOS, LAL, 98, 105),
        ("0022500103", datetime(2025, 11, 15), LAL, GSW, 99, 101),
        ("0022500104", datetime(2025, 11, 22), GSW, BOS, 130, 110),
        ("0022500105", datetime(2025, 11, 29), BOS, GSW, 90, 112),
        ("0022500106", datetime(2025, 12, 6), LAL, BOS, 101, 117),
        ("0022500107", datetime(2025, 12, 13), GSW, LAL, 100, 100 + 2),
    ]
    for n, (gid, date, home, away, hs, vs) in enumerate(finals, start=1):
        db.add(models.Game(id=n, nba_game_id=gid, game_date=date, status="Final", home_team_id=home,
                           visitor_team_id=away, home_score=hs, visitor_score=vs))
    db.add(models.Game(id=8, nba_game_id=LIVE_GAME, game_date=datetime(2026, 1, 15), status="7:30 pm ET",
                       home_team_id=LAL, visitor_team_id=BOS))
    db.add(models.Game(id=9, nba_game_id=OLD_GAME, game_date=datetime(2026, 1, 3), status="Final",
                       home_team_id=GSW, visitor_team_id=LAL, home_score=111, visitor_score=109))
    # jogo de 5 jan sem resultado — o update de resultados preenche
    db.add(models.Game(id=10, nba_game_id="0022600005", game_date=datetime(2026, 1, 5), status="7:00 pm ET",
                       home_team_id=LAL, visitor_team_id=BOS))

    # props + gamelogs (hit rates distintos para a ordenação ser estável)
    props = [("LeBron James", 2544, "player_points", 24.5, 1.85, 1.95),
             ("LeBron James", 2544, "player_assists", 7.5, 1.9, 1.9),
             ("Jayson Tatum", 1628369, "player_points", 27.5, 1.8, 2.0),
             ("Jaylen Brown", None, "player_rebounds", 5.5, 1.7, 2.1),        # sem player_id → match por nome
             ("Anthony Davis", 203076, "player_xpto", 1.5, 1.5, 2.5)]         # mercado desconhecido
    for name, pid, market, line, over, under in props:
        db.add(models.PlayerProp(player_name=name, player_id=pid, market_key=market, line=line,
                                 over_odds=over, under_odds=under))
    pts = {2544: [30, 22, 28, 25, 19, 31], 1628369: [27, 26, 35, 20, 29, 31], 1627759: [6, 4, 8, 7, 3, 9]}
    ast = {2544: [8, 9, 5, 7, 10, 6], 1628369: [4] * 6, 1627759: [2] * 6}
    for n, pid in enumerate(pts):
        for i in range(6):
            p, a, r = pts[pid][i], ast[pid][i], (pts[pid][i] // 3)
            db.add(models.PlayerGameLog(
                id=1000 + n * 10 + i, player_id=pid, game_id=f"00225009{i}{pid % 10}", game_date=datetime(2025, 12, 1 + i),
                pts=p, ast=a, reb=r, stl=1, blk=0, tov=2, min=34.0, fg3m=2, fgm=9, fga=18, fg3a=6,
                pts_ast=p + a, pts_reb=p + r, ast_reb=a + r, pts_ast_reb=p + a + r, opponent_team_abbr="BOS"))
    db.commit()

    # NBA simulada
    def fake_pbp(game_id):
        if game_id == OLD_GAME:
            raise RuntimeError("live sem dados para jogos antigos")
        return PBP

    monkeypatch.setattr(nba_live, "_fetch_scoreboard", lambda: SCOREBOARD)
    monkeypatch.setattr(nba_live, "_fetch_boxscore", lambda gid: BOXSCORE)
    monkeypatch.setattr(nba_live, "_fetch_playbyplay", fake_pbp)
    monkeypatch.setattr(nba_live, "_fetch_playbyplay_v2", lambda gid: PBP_V2)

    class FakeScoreboardV2:
        def __init__(self, game_date, timeout=None):
            self.game_date = game_date

        def get_dict(self):
            return SCOREBOARD_V2_DATE

    monkeypatch.setattr(scoreboardv2, "ScoreboardV2", FakeScoreboardV2)
    monkeypatch.setattr("time.sleep", lambda s: None)

    # scraper de lineups: substituir onde quer que esteja importado
    import services.lineups_scraper as ls
    original = ls.get_lineups_for_teams
    fake = lambda away, home, date=None: json.loads(json.dumps(LINEUPS))
    for mod in list(sys.modules.values()):
        if getattr(mod, "get_lineups_for_teams", None) is original:
            monkeypatch.setattr(mod, "get_lineups_for_teams", fake)
    return db


@pytest.mark.parametrize("name,url", [
    ("games_por_data", "/games/?date_str=2026-01-05"),
    ("game_info", f"/games/{LIVE_GAME}/info"),
    ("game_lineups", f"/games/{LIVE_GAME}/lineups"),
    ("head_to_head", f"/games/{LIVE_GAME}/head-to-head"),
    ("top_props", f"/games/{LIVE_GAME}/top-props"),
    ("top_props_lookback3", f"/games/{LIVE_GAME}/top-props?lookback=3"),
    ("boxscore", f"/games/{LIVE_GAME}/boxscore"),
    ("shots", f"/games/{LIVE_GAME}/shots"),
    ("playbyplay_live", f"/games/{LIVE_GAME}/playbyplay"),
    ("playbyplay_v2", f"/games/{OLD_GAME}/playbyplay"),
    ("blowout_risk", f"/games/{LIVE_GAME}/blowout-risk"),
    ("live_scoreboard", "/live-scoreboard"),
    ("live_stats", f"/bets/live-stats?player_ids=2544,1628369,203076&game_ids={LIVE_GAME}"),
])
def test_snapshot(client, mundo, name, url):
    check(name, get_after_worker(client, url))


def test_snapshot_historico_apostas(client, mundo, make_user, login):
    user = make_user()
    bet = models.Bet(id=1, user_id=user.id, wager_amount=50, total_odds=3.5, potential_payout=175, status="PENDING",
                     created_at=datetime(2026, 1, 14, 12, 0))
    mundo.add(bet)
    mundo.flush()
    mundo.add(models.BetItem(bet_id=bet.id, player_id=2544, player_name="LeBron James", stat_key="player_points",
                             stat_label="PTS", line=24.5, selection="OVER", odds=1.85, game_id=LIVE_GAME,
                             game_date=datetime(2026, 1, 15), opponent_team_id=BOS, opponent_team_name="Boston Celtics"))
    mundo.add(models.BetItem(bet_id=bet.id, player_id=1628369, player_name="Jayson Tatum", stat_key="player_points",
                             stat_label="PTS", line=27.5, selection="UNDER", odds=1.9,
                             game_date=datetime(2025, 12, 3)))  # sem adversário → vem do gamelog
    mundo.commit()
    check("bets_history", login(user).get("/bets/history"))


def test_erros_mantem_formato(client, mundo):
    r = client.get("/games/999999/info")
    assert r.status_code == 404 and r.json() == {"detail": "Game not found"}
    r = client.get("/games/?date_str=05-01-2026")
    assert r.status_code == 400 and r.json() == {"detail": "Invalid date format. Use YYYY-MM-DD"}


# --- stats -------------------------------------------------------------------

SHOTCHART_ROWS = {
    "headers": ["SHOT_ZONE_BASIC", "SHOT_MADE_FLAG", "SHOT_TYPE", "LOC_X"],
    "rows": [
        ["Restricted Area", 1, "2PT Field Goal", 5], ["Restricted Area", 1, "2PT Field Goal", -3],
        ["Restricted Area", 0, "2PT Field Goal", 0], ["In The Paint (Non-RA)", 0, "2PT Field Goal", 40],
        ["Mid-Range", 1, "2PT Field Goal", -120], ["Left Corner 3", 1, "3PT Field Goal", -230],
        ["Above the Break 3", 1, "3PT Field Goal", -100], ["Above the Break 3", 0, "3PT Field Goal", 150],
        ["Above the Break 3", 1, "3PT Field Goal", 0], ["Backcourt", 0, "3PT Field Goal", 10],
    ],
}


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


@pytest.fixture
def mundo_stats(mundo, monkeypatch):
    """Acrescenta jogos da equipa (com e sem a estrela, alguns blowouts) e a NBA stats simulada."""
    db = mundo
    db.add(models.Player(id=1630559, name="Austin Reaves", team_id=LAL, image="1630559.png", position="G"))
    # 8 jogos terminados dos Lakers: margens 20, 16 (blowouts) e o resto renhidos
    margins = [20, 16, 3, 5, 2, 18, 4, 1]
    for i, m in enumerate(margins):
        db.add(models.Game(id=101 + i, nba_game_id=f"00225002{i:02d}", game_date=datetime(2025, 10, 22 + i),
                           status="Final", home_team_id=LAL, visitor_team_id=GSW, home_score=100 + m, visitor_score=100))
    db.add(models.Game(id=200, nba_game_id="0022699999", game_date=datetime(2099, 1, 1), status="8:00 pm ET",
                       home_team_id=BOS, visitor_team_id=LAL))

    def log(pid, i, minutes, pts, opp="GSW"):
        db.add(models.PlayerGameLog(
            id=2000 + (pid % 1000) * 10 + i, player_id=pid, game_id=f"00225002{i:02d}", game_date=datetime(2025, 10, 22 + i), pts=pts, ast=4, reb=6,
            stl=1, blk=0, tov=1, min=minutes, fg3m=1, fgm=7, fga=15 + i, fg3a=4,
            pts_ast=pts + 4, pts_reb=pts + 6, ast_reb=10, pts_ast_reb=pts + 10, opponent_team_abbr=opp))

    for i, mins in enumerate([28, 30, 37, 38, 36]):            # LeBron só nos jogos 0-4
        log(2544, i, mins, 20 + i, opp="BOS" if i % 2 else "GSW")
    for i in range(8):
        log(203076, i, [36, 35, 30, 31, 29, 36, 38, 37][i], 18 + i)   # Davis: mais minutos sem LeBron
        log(1630559, i, [30, 31, 22, 24, 21, 33, 30, 29][i], 12 + i)  # Reaves: mais minutos nos blowouts
    db.commit()

    from cache import cache_set
    from services.nba_stats import NBAStatsService
    from services.tracking_stats import TrackingStatsService

    def fake_update(self, pid, force=False):  # como um sucesso real: marca o jogador como atualizado
        cache_set(f"gamelog_updated:{pid}", 1, 60)
        return True

    monkeypatch.setattr(NBAStatsService, "update_player_gamelog", fake_update)
    monkeypatch.setattr(TrackingStatsService, "get_player_tracking_stats",
                        lambda self, pid: {"drives": 12.5, "touches": 70.1})

    import curl_cffi.requests
    calls = []

    def fake_get(url, params=None, **kw):
        calls.append(params)
        return FakeResponse({"resultSets": [{"headers": SHOTCHART_ROWS["headers"], "rowSet": SHOTCHART_ROWS["rows"]}]})

    monkeypatch.setattr(curl_cffi.requests, "get", fake_get)
    return calls


@pytest.mark.parametrize("name,url", [
    ("stats_history", "/stats/player/2544/history?limit=20"),
    ("stats_history_opp", "/stats/player/2544/history?opponent=BOS"),
    ("domino_effect", "/stats/player/2544/domino-effect"),
    ("rotation_predictor", "/stats/player/2544/rotation-predictor"),
    ("blowout_bench", "/stats/player/2544/blowout-bench"),
    ("shot_zones", "/stats/player/2544/shot-zones"),
    ("defensive_zones", "/stats/player/2544/opponent-defensive-zones"),
])
def test_snapshot_stats(client, mundo_stats, name, url):
    check(name, get_after_worker(client, url))


def test_snapshot_history_premium(client, mundo_stats, make_user, login):
    login(make_user(tier="premium"))
    check("stats_history_sem_davis", get_after_worker(client, "/stats/player/2544/history?without_teammate_ids=203076"))
    check("stats_history_com_reaves", get_after_worker(client, "/stats/player/2544/history?with_teammate_ids=1630559&limit=3"))


def test_shot_zones_usam_cache(client, mundo_stats):
    import worker
    # 1º pedido: ainda sem dados -> 503 e o pedido fica na fila (a API não vai à NBA)
    assert client.get("/stats/player/2544/shot-zones").status_code == 503
    assert len(mundo_stats) == 0
    worker.process_nba_requests()
    assert len(mundo_stats) == 1
    for _ in range(3):
        assert client.get("/stats/player/2544/shot-zones").status_code == 200
    assert len(mundo_stats) == 1


def test_stats_erros(client, mundo_stats):
    assert client.get("/stats/player/1/domino-effect").json() == {"detail": "Player not found"}
    assert client.get("/stats/player/201939/rotation-predictor").json() == {"detail": "Not enough game data"}
    assert client.get("/stats/player/2544/history?without_teammate_ids=1").status_code == 401
