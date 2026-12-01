"""Linhas de props vindas do pt-odds-api (services/bookmaker_props.py)."""
import pytest

import models
from services import bookmaker_props
from services.bookmaker_props import match_player, pick_main_line, save_props

HOME, AWAY = "Cleveland Cavaliers", "Indiana Pacers"


def _prop(player, market, line, over, under, bookmaker="leon", home=HOME, away=AWAY):
    return {
        "bookmaker": bookmaker, "home_team": home, "away_team": away, "kickoff": None,
        "player": player, "market": market, "line": line, "over": over, "under": under,
    }


@pytest.fixture
def rosters(db):
    cle = models.Team(id=1, name=HOME)
    ind = models.Team(id=2, name=AWAY)
    phx = models.Team(id=3, name="Phoenix Suns")
    db.add_all([cle, ind, phx])
    db.add_all([
        models.Player(id=10, name="Donovan Mitchell", team_id=1),
        models.Player(id=11, name="James Harden", team_id=1),
        models.Player(id=20, name="Tyrese Haliburton", team_id=2),
        models.Player(id=21, name="Aaron Nesmith", team_id=2),
        models.Player(id=22, name="Kelly Oubre Jr.", team_id=2),
        models.Player(id=30, name="Devin Booker", team_id=3),
        models.Player(id=31, name="Brook Lopez", team_id=3),
        models.Player(id=32, name="Jalen Green", team_id=3),
    ])
    db.commit()


def _players(db):
    return db.query(models.Player).all()


@pytest.mark.parametrize("name,expected", [
    ("Donovan Mitchell", 10),
    ("Haliburton, Tyrese", 20),     # apelido primeiro
    ("AARON NESMITH", 21),          # maiúsculas
    ("Booker Devin", 30),           # ordem trocada, sem vírgula
    ("Brook Robert Lopez", 31),     # nome do meio a mais
    ("Kelly Oubre", 22),            # sem o Jr.
    ("Nobody Here", None),
])
def test_match_player_aceita_as_variantes_das_casas(db, rosters, name, expected):
    found = match_player(name, _players(db))
    assert (found.id if found else None) == expected


def test_match_player_ambiguo_nao_escolhe(db):
    a = models.Player(id=1, name="Jalen Williams")
    b = models.Player(id=2, name="Jaylin Williams")
    assert match_player("J. Williams", [a, b]) is None


def test_pick_main_line_escolhe_a_mais_equilibrada():
    options = [
        _prop("James Harden", "player_assists", 6.5, 1.58, 2.15),
        _prop("James Harden", "player_assists", 7.5, 1.97, 1.69),
        _prop("James Harden", "player_assists", 7.5, 1.85, 1.85, bookmaker="22bet"),
    ]
    assert pick_main_line(options)["bookmaker"] == "22bet"


def test_save_props_grava_com_o_nome_e_id_da_bd(db, rosters):
    result = save_props(db, [
        _prop("Haliburton, Tyrese", "player_assists", 9.5, 1.9, 1.9),
        _prop("Tyrese Haliburton", "player_assists", 8.5, 1.6, 2.3, bookmaker="22bet"),
        _prop("Donovan Mitchell", "player_points", 26.5, 1.87, 1.77),
    ])

    rows = {(p.player_name, p.market_key): p for p in db.query(models.PlayerProp).all()}
    assert result == {"saved": 2, "unmatched": 0, "deleted": 0}
    assert set(rows) == {("Tyrese Haliburton", "player_assists"), ("Donovan Mitchell", "player_points")}
    hali = rows[("Tyrese Haliburton", "player_assists")]
    # as duas casas contam para a escolha; a da Leon é a mais equilibrada
    assert (hali.player_id, hali.line, hali.over_odds, hali.under_odds) == (20, 9.5, 1.9, 1.9)


def test_save_props_atualiza_e_apaga_as_que_sairam(db, rosters):
    db.add_all([
        models.PlayerProp(player_name="Donovan Mitchell", market_key="player_points",
                          player_id=10, line=24.5, over_odds=1.9, under_odds=1.9),
        models.PlayerProp(player_name="Devin Booker", market_key="player_points",
                          player_id=30, line=27.5, over_odds=1.9, under_odds=1.9),
    ])
    db.commit()

    result = save_props(db, [_prop("Donovan Mitchell", "player_points", 26.5, 1.87, 1.77)])

    rows = db.query(models.PlayerProp).all()
    assert result["deleted"] == 1
    assert [(r.player_name, r.line) for r in rows] == [("Donovan Mitchell", 26.5)]


def test_save_props_sem_props_nao_apaga_nada(db, rosters):
    db.add(models.PlayerProp(player_name="Devin Booker", market_key="player_points",
                             player_id=30, line=27.5, over_odds=1.9, under_odds=1.9))
    db.commit()

    assert save_props(db, []) == {"saved": 0, "unmatched": 0, "deleted": 0}
    assert db.query(models.PlayerProp).count() == 1


def test_save_props_procura_so_nos_planteis_do_jogo(db, rosters):
    # "Jalen Green" existe na BD (Suns), mas o jogo é Cavaliers–Pacers: não pode ligar a ele
    db.add(models.Player(id=40, name="Jalen Greene", team_id=2))
    db.commit()

    save_props(db, [_prop("Jalen Green", "player_points", 15.5, 1.9, 1.9)])

    row = db.query(models.PlayerProp).one()
    assert (row.player_name, row.player_id) == ("Jalen Green", None)


def test_save_props_jogador_desconhecido_fica_sem_id(db, rosters):
    result = save_props(db, [_prop("Rookie Nobody", "player_points", 5.5, 1.9, 1.9)])

    row = db.query(models.PlayerProp).one()
    assert result["unmatched"] == 1
    assert (row.player_name, row.player_id) == ("Rookie Nobody", None)


def test_job_usa_o_pt_odds_api(db, rosters, monkeypatch):
    import clients.pt_odds as pt_odds
    monkeypatch.setattr(pt_odds, "fetch_nba_props",
                        lambda: [_prop("James Harden", "player_points", 19.5, 1.87, 1.77)])

    result = bookmaker_props.run_bookmaker_props_job(db)

    assert result["saved"] == 1
    assert db.query(models.PlayerProp).one().player_id == 11


def test_cliente_sem_url_falha_de_forma_explicita(monkeypatch):
    import clients.pt_odds as pt_odds
    import config
    monkeypatch.setattr(config, "PT_ODDS_URL", "")
    with pytest.raises(pt_odds.PtOddsUnavailable):
        pt_odds.fetch_nba_props()


def test_melhor_odd_de_cada_lado_e_comparacao_por_casa(db, rosters):
    save_props(db, [
        _prop("Donovan Mitchell", "player_points", 26.5, 1.87, 1.90),
        _prop("Donovan Mitchell", "player_points", 25.5, 1.70, 2.10),
        _prop("Donovan Mitchell", "player_points", 26.5, 1.95, 1.80, bookmaker="22bet"),
        _prop("Donovan Mitchell", "player_points", 27.5, 2.20, 1.62, bookmaker="22bet"),
    ])

    row = db.query(models.PlayerProp).one()
    # a linha principal é 26.5 (a mais equilibrada); a melhor odd de cada lado
    # pode vir de casas diferentes
    assert row.line == 26.5
    assert (row.over_odds, row.over_book) == (1.95, "22Bet")
    assert (row.under_odds, row.under_book) == (1.90, "Leon")
    assert row.offers == [
        {"bookmaker": "22Bet", "line": 26.5, "over_odds": 1.95, "under_odds": 1.80},
        {"bookmaker": "Leon", "line": 26.5, "over_odds": 1.87, "under_odds": 1.90},
    ]


def test_casa_sem_a_linha_principal_mostra_a_mais_proxima(db, rosters):
    save_props(db, [
        _prop("James Harden", "player_assists", 7.5, 1.85, 1.85),
        _prop("James Harden", "player_assists", 6.5, 1.55, 2.30, bookmaker="22bet"),
        _prop("James Harden", "player_assists", 9.5, 2.60, 1.45, bookmaker="22bet"),
    ])

    row = db.query(models.PlayerProp).one()
    # a 22Bet não tem 7.5: não entra na melhor odd, mas aparece com a linha dela
    assert (row.line, row.over_book, row.under_book) == (7.5, "Leon", "Leon")
    assert row.offers == [
        {"bookmaker": "Leon", "line": 7.5, "over_odds": 1.85, "under_odds": 1.85},
        {"bookmaker": "22Bet", "line": 6.5, "over_odds": 1.55, "under_odds": 2.30},
    ]


def test_analysis_e_historico_devolvem_a_comparacao(client, db, rosters, make_user, login):
    save_props(db, [
        _prop("Donovan Mitchell", "player_points", 26.5, 1.87, 1.90),
        _prop("Donovan Mitchell", "player_points", 26.5, 1.95, 1.80, bookmaker="22bet"),
    ])

    login(make_user(tier="premium"))
    body = client.get("/props/analysis").json()
    assert body[0]["over_odds"] == 1.95 and body[0]["over_book"] == "22Bet"
    assert [o["bookmaker"] for o in body[0]["offers"]] == ["22Bet", "Leon"]

    line = client.get("/stats/player/10/history").json()["prop_lines"]["player_points"]
    assert (line["under_odds"], line["under_book"]) == (1.90, "Leon")
    assert len(line["offers"]) == 2
