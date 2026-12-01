"""Alertas no Telegram (services/telegram_alerts.py, routers/telegram.py)."""
import pytest

import config
import models
from clients import telegram
from services import telegram_alerts as ta

CHAT = 555


@pytest.fixture
def bot(monkeypatch):
    """Bot falso: guarda as mensagens enviadas e devolve os updates que lhe pusermos."""
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setattr(config, "TELEGRAM_BOT_USERNAME", "PropWizardBot")
    state = {"sent": [], "updates": [], "blocked": set()}

    def send(chat_id, text):
        if chat_id in state["blocked"]:
            raise telegram.TelegramBlocked("blocked")
        state["sent"].append((chat_id, text))

    def updates(offset):
        return [u for u in state["updates"] if offset is None or u["update_id"] >= offset]

    monkeypatch.setattr(telegram, "send_message", send)
    monkeypatch.setattr(telegram, "get_updates", updates)
    return state


def _msg(update_id, text, chat=CHAT):
    return {"update_id": update_id, "message": {"chat": {"id": chat}, "text": text}}


def test_ligar_com_o_codigo_e_desligar_com_parar(db, make_user, bot):
    user = make_user()
    url = ta.create_link(user)
    code = url.split("start=")[1]
    assert url.startswith("https://t.me/PropWizardBot?start=")

    bot["updates"] = [_msg(1, f"/start {code}")]
    assert ta.process_updates(db) == 1
    db.refresh(user)
    assert user.telegram_chat_id == CHAT and user.telegram_alerts == ta.DEFAULT_PREFS
    assert "Conta ligada" in bot["sent"][-1][1]

    # o mesmo update não é tratado duas vezes (offset)
    assert ta.process_updates(db) == 0

    # o código é de uso único
    bot["updates"].append(_msg(2, f"/start {code}", chat=777))
    ta.process_updates(db)
    assert "expirou" in bot["sent"][-1][1]

    bot["updates"].append(_msg(3, "/parar"))
    ta.process_updates(db)
    db.refresh(user)
    assert user.telegram_chat_id is None


def test_sem_token_nao_faz_nada(db, monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "")
    assert ta.process_updates(db) == 0
    assert ta.notify_status_changes(db, 0) == 0


def _bet(db, user, status="PENDING", result=None, player=("LeBron James", 2544)):
    bet = models.Bet(user_id=user.id, wager_amount=10, total_odds=1.9, potential_payout=19, status=status)
    db.add(bet)
    db.flush()
    db.add(models.BetItem(bet_id=bet.id, player_id=player[1], player_name=player[0], stat_key="pts",
                          stat_label="PTS", line=24.5, selection="OVER", odds=1.9, result=result))
    db.commit()
    return bet


def test_aviso_de_aposta_corrigida(db, make_user, bot):
    user = make_user()
    user.telegram_chat_id = CHAT
    other = make_user()                      # sem Telegram: não recebe nada
    db.commit()
    won = _bet(db, user, status="WON", result="WON")
    pending = _bet(db, user)
    _bet(db, other, status="LOST", result="LOST")

    assert ta.notify_graded_bets(db, [won.id, pending.id]) == 1
    chat, text = bot["sent"][0]
    assert chat == CHAT and "Aposta ganha" in text and "LeBron James Over 24.5 PTS" in text

    user.telegram_alerts = {**ta.DEFAULT_PREFS, "bets": False}
    db.commit()
    assert ta.notify_graded_bets(db, [won.id]) == 0


def test_bot_bloqueado_desliga_a_conta(db, make_user, bot):
    user = make_user()
    user.telegram_chat_id = CHAT
    db.commit()
    bet = _bet(db, user, status="WON", result="WON")
    bot["blocked"].add(CHAT)

    assert ta.notify_graded_bets(db, [bet.id]) == 0
    db.refresh(user)
    assert user.telegram_chat_id is None


def _status(db, name, pid, status):
    h = models.PlayerStatusHistory(player_name=name, player_id=pid, team="LAL", game_date="2026-12-01", status=status)
    db.add(h)
    db.commit()
    return h


def test_aviso_de_ausencias_com_props(db, make_user, bot):
    premium = make_user(tier="premium")
    free = make_user()
    sem_alerta = make_user(tier="premium")
    premium.telegram_chat_id, free.telegram_chat_id, sem_alerta.telegram_chat_id = 101, 102, 103
    sem_alerta.telegram_alerts = {**ta.DEFAULT_PREFS, "prop_injuries": False}
    db.add(models.Player(id=203076, name="Anthony Davis"))
    db.flush()
    db.add(models.PlayerProp(player_name="Anthony Davis", player_id=203076, market_key="player_rebounds",
                             line=11.5, over_odds=1.9, under_odds=1.9))
    db.commit()

    _status(db, "Austin Reaves", 1630559, "out")          # sem props: não interessa
    _status(db, "LeBron James", 2544, "doubtful")         # duvidoso não chega
    _status(db, "Anthony Davis", 203076, "out")           # tem props

    assert ta.notify_status_changes(db, 0) == 1
    (chat, text), = bot["sent"]
    assert chat == 101 and "Anthony Davis" in text and "OUT" in text
    assert "Reaves" not in text and "LeBron" not in text

    # só os registos novos (id > after_id)
    bot["sent"].clear()
    last = db.query(models.PlayerStatusHistory).order_by(models.PlayerStatusHistory.id.desc()).first().id
    assert ta.notify_status_changes(db, last) == 0


def test_endpoints(client, db, make_user, login, bot, monkeypatch):
    assert client.get("/telegram").status_code == 401
    user = make_user()
    login(user)

    status = client.get("/telegram").json()
    assert status["available"] and not status["linked"] and status["prefs"]["bets"]

    assert client.post("/telegram/link").json()["url"].startswith("https://t.me/PropWizardBot?start=")
    assert client.post("/telegram/test").status_code == 400          # ainda não ligada

    user.telegram_chat_id = CHAT
    db.commit()
    assert client.post("/telegram/test").json()["linked"]
    assert bot["sent"][-1][0] == CHAT

    prefs = {"bets": False, "lineups": True, "prop_injuries": False}
    assert client.put("/telegram/prefs", json=prefs).json()["prefs"] == prefs
    assert client.delete("/telegram/link").json()["linked"] is False

    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "")
    assert client.get("/telegram").json()["available"] is False
    assert client.post("/telegram/link").status_code == 503


ROTOWIRE_GAME = """
<div class="lineup is-nba">
  <div class="lineup__abbr">BOS</div><div class="lineup__abbr">LAL</div>
  <ul class="lineup__list is-visit">
    <li class="lineup__status is-confirmed">Confirmed Lineup</li>
    <li class="lineup__player is-pct-play-100"><div class="lineup__pos">PG</div><a title="Jrue Holiday">J. Holiday</a></li>
    <li class="lineup__player is-pct-play-100"><div class="lineup__pos">SG</div><a title="Derrick White">D. White</a></li>
    <li class="lineup__player is-pct-play-100"><div class="lineup__pos">SF</div><a title="Jaylen Brown">J. Brown</a></li>
    <li class="lineup__player is-pct-play-100"><div class="lineup__pos">PF</div><a title="Jayson Tatum">J. Tatum</a></li>
    <li class="lineup__player is-pct-play-100"><div class="lineup__pos">C</div><a title="Kristaps Porzingis">K. Porzingis</a></li>
  </ul>
  <ul class="lineup__list is-home">
    <li class="lineup__status is-expected">Expected Lineup</li>
    <li class="lineup__player is-pct-play-100"><div class="lineup__pos">PG</div><a title="Austin Reaves">A. Reaves</a></li>
  </ul>
</div>
"""


def test_scraper_distingue_confirmado_de_previsto():
    from bs4 import BeautifulSoup

    from services.lineups_scraper import parse_game_container

    game = parse_game_container(BeautifulSoup(ROTOWIRE_GAME, "html.parser").find("div", class_="lineup"))
    assert (game["away_team"], game["away_confirmed"]) == ("BOS", True)
    assert (game["home_team"], game["home_confirmed"]) == ("LAL", False)


def test_aviso_de_cinco_inicial_confirmado(db, make_user, bot):
    from bs4 import BeautifulSoup

    from services.lineups_scraper import parse_game_container

    quer = make_user()
    nao_quer = make_user()                                   # por defeito está desligado
    quer.telegram_chat_id, nao_quer.telegram_chat_id = 201, 202
    quer.telegram_alerts = {**ta.DEFAULT_PREFS, "lineups": True}
    db.commit()
    lineups = {"games": [parse_game_container(BeautifulSoup(ROTOWIRE_GAME, "html.parser").find("div", class_="lineup"))]}

    assert ta.notify_confirmed_lineups(db, lineups, "2026-12-01") == 1
    (chat, text), = bot["sent"]
    assert chat == 201 and "BOS" in text and "@ LAL" in text and "PG Jrue Holiday" in text and "Porzingis" in text
    assert "Reaves" not in text                              # os Lakers ainda são só previstos

    # a mesma equipa não é avisada duas vezes no mesmo dia
    assert ta.notify_confirmed_lineups(db, lineups, "2026-12-01") == 0
