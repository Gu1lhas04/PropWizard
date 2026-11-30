"""Classificação, defesa das equipas e defesa por posição."""
from datetime import datetime

import pytest

import models
from services import history_tracking, rankings

LAL, BOS, GSW = 1610612747, 1610612738, 1610612744


@pytest.fixture
def epoca(db):
    for tid, name in [(LAL, "Los Angeles Lakers"), (BOS, "Boston Celtics"), (GSW, "Golden State Warriors")]:
        db.add(models.Team(id=tid, name=name, image=f"{tid}.png"))
    db.flush()
    # (id, casa, fora, pts casa, pts fora) — época 2025-26 (NBA_SEASON fixado no conftest)
    jogos = [
        ("G1", LAL, BOS, 110, 100), ("G2", BOS, LAL, 120, 105), ("G3", LAL, GSW, 99, 101),
        ("G4", GSW, BOS, 130, 90), ("G5", LAL, BOS, 115, 112),
    ]
    for i, (gid, home, away, hs, vs) in enumerate(jogos):
        db.add(models.Game(nba_game_id=gid, game_date=datetime(2025, 11, 1 + i), status="Final",
                           home_team_id=home, visitor_team_id=away, home_score=hs, visitor_score=vs))
    # jogo da época passada e jogo por jogar: não contam
    db.add(models.Game(nba_game_id="OLD", game_date=datetime(2025, 3, 1), status="Final",
                       home_team_id=GSW, visitor_team_id=LAL, home_score=150, visitor_score=80))
    db.add(models.Game(nba_game_id="FUT", game_date=datetime(2099, 1, 1), status="8:00 pm ET",
                       home_team_id=LAL, visitor_team_id=GSW))

    # jogadores: um SG e um PG dos Celtics (posição detalhada), um "Guard" sem detalhe, um "Center"
    for pid, name, team, pos, detail in [
        (1, "Base Celtics", BOS, "Guard", "PG"), (2, "Extremo Celtics", BOS, "Guard", "SG"),
        (3, "Guard Sem Detalhe", GSW, "Guard", None), (4, "Poste Warriors", GSW, "Center", None),
    ]:
        db.add(models.Player(id=pid, name=name, team_id=team, position=pos, position_detail=detail))
    db.flush()

    def log(pid, gid, opp, pts, reb, ast, fg3m=1):
        db.add(models.PlayerGameLog(player_id=pid, game_id=gid, game_date=datetime(2025, 11, int(gid[1])),
                                    opponent_team_abbr=opp, min=30, pts=pts, reb=reb, ast=ast, fg3m=fg3m,
                                    stl=1, blk=0, tov=2))
    # Celtics contra os Lakers em G1, G2 e G5
    for gid, pg, sg in [("G1", 20, 18), ("G2", 25, 30), ("G5", 15, 12)]:
        log(1, gid, "LAL", pg, 4, 9)
        log(2, gid, "LAL", sg, 5, 3, fg3m=4)
    log(2, "G4", "GSW", 10, 2, 1)             # SG dos Celtics contra os Warriors
    log(3, "G3", "LAL", 28, 3, 6)             # Guard sem detalhe: conta para G, não para PG/SG
    log(4, "G3", "LAL", 12, 15, 2)            # Center (NBA) conta para C
    db.commit()
    return db


def test_classificacao(epoca):
    s = rankings.standings(epoca)
    assert s["season"] == "2025-26"
    east = {r["team"]["abbr"]: r for r in s["east"]}
    west = {r["team"]["abbr"]: r for r in s["west"]}
    assert set(east) == {"BOS"} and set(west) == {"LAL", "GSW"}
    lal = west["LAL"]
    assert (lal["wins"], lal["losses"]) == (2, 2)              # G1 V, G2 D, G3 D, G5 V
    assert lal["home"] == "2-1" and lal["away"] == "0-1"
    assert lal["streak"] == "W1" and lal["last10"] == "2-2"
    gsw = west["GSW"]
    assert (gsw["wins"], gsw["losses"], gsw["rank"]) == (2, 0, 1)
    assert lal["rank"] == 2 and lal["games_behind"] == 1.0
    assert east["BOS"]["streak"] == "L2"


def test_defesa_das_equipas(epoca):
    rows = {r["team"]["abbr"]: r for r in rankings.team_defense(epoca)["teams"]}
    # Celtics: sofreram 110+105+130+115 em 4 jogos
    assert rows["BOS"]["opp_pts"] == round((110 + 105 + 130 + 115) / 4, 1)
    assert rows["BOS"]["ranks"]["opp_pts"] == 1                # quem mais sofre = 1º
    # ressaltos sofridos pelos Lakers: G1 (4+5), G2 (4+5), G3 (3+15), G5 (4+5) -> média 11.25
    assert rows["LAL"]["opp_reb"] == 11.2 or rows["LAL"]["opp_reb"] == 11.3


def test_dvp_sg(epoca):
    dvp = rankings.defense_vs_position(epoca, "sg")
    rows = {r["team"]["abbr"]: r for r in dvp["teams"]}
    assert dvp["position"] == "SG"
    assert rows["LAL"]["games"] == 3
    assert rows["LAL"]["pts"] == round((18 + 30 + 12) / 3, 1)
    assert rows["LAL"]["fg3m"] == 4.0
    assert rows["LAL"]["ranks"]["pts"] == 1                    # LAL concede mais a SG do que GSW
    assert rows["GSW"]["pts"] == 10.0


def test_dvp_grupo_g_usa_posicao_da_nba_sem_detalhe(epoca):
    rows = {r["team"]["abbr"]: r for r in rankings.defense_vs_position(epoca, "G")["teams"]}
    # G3: só o "Guard Sem Detalhe" (28 pts); G1/G2/G5: PG+SG dos Celtics
    assert rows["LAL"]["games"] == 4
    assert rows["LAL"]["pts"] == round((38 + 55 + 28 + 27) / 4, 1)


def test_dvp_pg_nao_conta_guard_sem_detalhe(epoca):
    rows = {r["team"]["abbr"]: r for r in rankings.defense_vs_position(epoca, "PG")["teams"]}
    assert rows["LAL"]["games"] == 3                           # G3 (guard sem detalhe) fica de fora


def test_dvp_c_usa_center_da_nba(epoca):
    rows = {r["team"]["abbr"]: r for r in rankings.defense_vs_position(epoca, "C")["teams"]}
    assert rows["LAL"]["reb"] == 15.0


def test_dvp_cobertura_e_posicao_invalida(epoca):
    from services.errors import ServiceError
    assert 0 < rankings.defense_vs_position(epoca, "SF")["coverage"] < 1
    with pytest.raises(ServiceError):
        rankings.defense_vs_position(epoca, "XX")


def test_endpoints(client, epoca):
    assert client.get("/rankings/standings").status_code == 200
    assert client.get("/rankings/team-defense").status_code == 200
    r = client.get("/rankings/defense-vs-position", params={"position": "SG"})
    assert r.status_code == 200 and r.json()["teams"][0]["team"]["abbr"] == "LAL"
    assert client.get("/rankings/defense-vs-position", params={"position": "XX"}).status_code == 400


def test_rotowire_preenche_a_posicao_detalhada(epoca):
    lineups = {"games": [{"away_team": "GSW", "home_team": "LAL",
                          "away_players": [{"name": "Guard Sem Detalhe", "status": "confirmed",
                                            "play_percentage": 100, "position": "SG"}],
                          "home_players": []}]}
    history_tracking.record_player_statuses(epoca, lineups, "2026-12-01")
    assert epoca.get(models.Player, 3).position_detail == "SG"
    assert epoca.get(models.Player, 3).position == "Guard"     # a posição da NBA não é alterada
