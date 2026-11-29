import pytest

import models


def _item(player_id=2544, game_id="0022600001", **overrides):
    item = dict(
        player_id=player_id, player_name="LeBron James", stat_key="player_points",
        stat_label="PTS", line=24.5, selection="over", odds=1.9, game_id=game_id,
    )
    item.update(overrides)
    return item


@pytest.fixture
def authed(make_user, login, player, future_game):
    user = make_user(balance=1000.0)
    return login(user), user


def test_aposta_valida_desconta_saldo(authed, db):
    client, user = authed
    r = client.post("/bets/place", json={"wager": 100, "items": [_item()]})
    assert r.status_code == 200, r.text
    assert r.json()["new_balance"] == 900.0

    bet = db.query(models.Bet).filter_by(user_id=user.id).one()
    assert bet.status == "PENDING"
    assert bet.potential_payout == pytest.approx(190.0)
    assert bet.items[0].selection == "OVER"


@pytest.mark.parametrize("payload", [
    {"wager": -100, "items": [_item()]},                       # valor negativo
    {"wager": 0, "items": [_item()]},                          # zero
    {"wager": 10, "items": []},                                # sem seleções
    {"wager": 10, "items": [_item(odds=1000)]},                # odds absurdas
    {"wager": 10, "items": [_item(odds=1.0)]},                 # odds <= 1
    {"wager": 10, "items": [_item(line=-5)]},                  # linha negativa
    {"wager": 10, "items": [_item(stat_key="player_xpto")]},   # mercado inválido
    {"wager": 10, "items": [_item(selection="talvez")]},       # selection inválida
    {"wager": 10, "items": [_item()] * 16},                    # seleções a mais
], ids=["negativo", "zero", "vazio", "odds-1000", "odds-1", "linha-neg", "mercado", "selection", "16-itens"])
def test_payload_invalido_rejeitado(authed, payload):
    client, _ = authed
    assert client.post("/bets/place", json=payload).status_code == 422


def test_prop_duplicada(authed):
    client, _ = authed
    r = client.post("/bets/place", json={"wager": 10, "items": [_item(), _item(selection="under")]})
    assert r.status_code == 400


def test_jogador_inexistente(authed):
    client, _ = authed
    r = client.post("/bets/place", json={"wager": 10, "items": [_item(player_id=999)]})
    assert r.status_code == 400


def test_saldo_insuficiente(authed, db):
    client, user = authed
    r = client.post("/bets/place", json={"wager": 5000, "items": [_item()]})
    assert r.status_code == 400
    wallet = db.query(models.Wallet).filter_by(user_id=user.id).one()
    db.refresh(wallet)
    assert wallet.balance == 1000.0


@pytest.mark.parametrize("status,dias", [("Final", -1), ("Q3 5:12", 0)], ids=["terminado", "a-decorrer"])
def test_jogo_ja_comecou(authed, db, status, dias):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    client, _ = authed
    day = datetime.now(ZoneInfo("America/New_York")).replace(tzinfo=None) + timedelta(days=dias)
    db.add(models.Game(nba_game_id="0022600099", game_date=day, status=status))
    db.commit()
    r = client.post("/bets/place", json={"wager": 10, "items": [_item(game_id="0022600099")]})
    assert r.status_code == 400
    assert "começou" in r.json()["detail"]


def test_sem_login(client, player, future_game):
    assert client.post("/bets/place", json={"wager": 10, "items": [_item()]}).status_code == 401
