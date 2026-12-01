"""Classificação das apostas simuladas e ligas entre amigos (services/leagues.py)."""
from datetime import datetime, timedelta, timezone

import models


def _bet(db, user, status, wager=10.0, odds=(2.0,), results=None, days_ago=1):
    bet = models.Bet(user_id=user.id, wager_amount=wager, potential_payout=0, status=status,
                     total_odds=1.0, created_at=datetime.now(timezone.utc) - timedelta(days=days_ago))
    db.add(bet)
    db.flush()
    for i, o in enumerate(odds):
        db.add(models.BetItem(bet_id=bet.id, player_id=1, player_name="P", stat_key="pts", stat_label="PTS",
                              line=10.5, selection="OVER", odds=o, result=(results or [None] * len(odds))[i]))
    db.commit()


def _named(make_user, db, name, **kw):
    u = make_user(**kw)
    u.username = name
    db.commit()
    return u


def test_nome_publico(client, db, make_user, login):
    login(_named(make_user, db, "ana"))
    assert client.put("/profile/username", json={"username": "x"}).status_code == 400
    assert client.put("/profile/username", json={"username": "com espaço"}).status_code == 400
    assert client.put("/profile/username", json={"username": "Guilherme_10"}).json() == {"username": "Guilherme_10"}
    assert client.get("/api/auth/me").json()["username"] == "Guilherme_10"

    login(make_user())
    # único, sem distinguir maiúsculas
    assert client.put("/profile/username", json={"username": "guilherme_10"}).status_code == 409


def test_classificacao_geral(client, db, make_user, login):
    ana = _named(make_user, db, "ana")
    rui = _named(make_user, db, "rui")
    anonimo = make_user()                         # sem nome público: não aparece
    _bet(db, ana, "WON")                          # +10
    _bet(db, ana, "LOST")                         # -10  → 0
    _bet(db, rui, "WON", odds=(2.0, 3.0), results=["WON", "VOID"])   # anulada sai: +10
    _bet(db, rui, "WON", days_ago=20)             # fora dos 7 dias
    _bet(db, rui, "PENDING")                      # pendente não conta
    _bet(db, anonimo, "WON", odds=(10.0,))

    login(ana)
    week = client.get("/leaderboard?period=7d").json()
    assert [(r["username"], r["profit"]) for r in week["rows"]] == [("rui", 10.0), ("ana", 0.0)]
    assert week["me"]["rank"] == 2 and week["me"]["is_me"]
    assert week["rows"][0]["roi"] == 100.0

    month = client.get("/leaderboard?period=30d").json()
    assert month["rows"][0]["profit"] == 20.0 and month["rows"][0]["bets"] == 2
    assert client.get("/leaderboard?period=1y").status_code == 422


def test_ligas(client, db, make_user, login):
    ana = _named(make_user, db, "ana")
    rui = _named(make_user, db, "rui")
    sem_nome = make_user()
    _bet(db, rui, "LOST")

    login(sem_nome)
    assert client.post("/leagues", json={"name": "Amigos"}).status_code == 400   # precisa de nome

    login(ana)
    league = client.post("/leagues", json={"name": "Amigos da NBA"}).json()
    assert league["members"] == 1 and league["is_owner"] and len(league["code"]) == 8

    login(rui)
    assert client.post("/leagues/join", json={"code": "NAOEXISTE"}).status_code == 404
    joined = client.post("/leagues/join", json={"code": league["code"].lower()}).json()   # aceita minúsculas
    assert joined["members"] == 2 and not joined["is_owner"]
    client.post("/leagues/join", json={"code": league["code"]})                         # outra vez: não duplica
    table = client.get(f"/leagues/{league['id']}?period=all").json()
    # todos os membros aparecem, mesmo sem apostas
    assert [(r["username"], r["profit"]) for r in table["rows"]] == [("ana", 0.0), ("rui", -10.0)]

    login(sem_nome)
    assert client.get(f"/leagues/{league['id']}").status_code == 404                  # não é membro

    # o dono sai: a liga passa para o membro seguinte
    login(ana)
    assert client.delete(f"/leagues/{league['id']}/membership").status_code == 204
    assert client.get("/leagues").json() == []
    login(rui)
    mine = client.get("/leagues").json()
    assert mine[0]["is_owner"] and mine[0]["members"] == 1

    # o último a sair apaga a liga
    client.delete(f"/leagues/{league['id']}/membership")
    assert db.query(models.League).count() == 0
