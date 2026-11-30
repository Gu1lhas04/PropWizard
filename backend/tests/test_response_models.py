"""response_model: as respostas seguem os schemas e casos-limite não dão 500."""
import models


def test_openapi_descreve_as_respostas(client):
    paths = client.get("/openapi.json").json()["paths"]

    def ref(path, method="get"):
        schema = paths[path][method]["responses"]["200"]["content"]["application/json"]["schema"]
        return schema.get("$ref") or schema.get("items", {}).get("$ref")

    assert ref("/api/auth/me").endswith("/MeResponse")
    assert ref("/wallet/balance").endswith("/BalanceResponse")
    assert ref("/bets/place", "post").endswith("/PlaceBetResponse")
    assert ref("/bets/history").endswith("/BetHistoryEntry")
    assert ref("/stats/player/{player_id}/history").endswith("/PlayerHistoryResponse")


def test_aposta_antiga_com_campos_vazios_nao_da_500(client, db, make_user, login, player):
    user = make_user()
    bet = models.Bet(user_id=user.id, wager_amount=10, total_odds=2, potential_payout=20, status="PENDING")
    db.add(bet)
    db.flush()
    db.add(models.BetItem(bet_id=bet.id, player_id=2544, player_name=None, stat_key=None, stat_label=None,
                          line=20.5, selection="OVER", odds=2.0))
    db.commit()
    r = login(user).get("/bets/history")
    assert r.status_code == 200
    item = r.json()[0]["items"][0]
    assert item["player_name"] == "" and item["stat"] == ""


def test_prop_sem_linha_e_ignorada(client, db, player):
    db.add(models.PlayerProp(player_name="LeBron James", player_id=2544, market_key="player_points",
                             line=None, over_odds=1.9, under_odds=1.9))
    db.add(models.PlayerProp(player_name="LeBron James", player_id=2544, market_key="player_assists",
                             line=7.5, over_odds=1.9, under_odds=1.9))
    db.commit()
    r = client.get("/stats/player/2544/history")
    assert r.status_code == 200
    assert list(r.json()["prop_lines"]) == ["player_assists"]
