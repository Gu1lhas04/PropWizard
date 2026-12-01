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


def test_avisos_de_lesoes(db, make_user, bot):
    com_aposta = make_user()
    premium = make_user(tier="premium")
    free = make_user()
    for i, u in enumerate((com_aposta, premium, free)):
        u.telegram_chat_id = 100 + i
    db.add(models.Player(id=203076, name="Anthony Davis"))
    db.flush()
    db.add(models.PlayerProp(player_name="Anthony Davis", player_id=203076, market_key="player_rebounds",
                             line=11.5, over_odds=1.9, under_odds=1.9))
    db.commit()
    _bet(db, com_aposta)                                   # aposta pendente no LeBron

    _status(db, "Austin Reaves", 1630559, "questionable")  # não interessa
    _status(db, "LeBron James", 2544, "doubtful")          # quem tem aposta nele
    _status(db, "Anthony Davis", 203076, "out")            # tem props: Premium

    assert ta.notify_status_changes(db, 0) == 2
    sent = dict(bot["sent"])
    assert "LeBron James" in sent[100] and "duvidoso" in sent[100] and "tens uma aposta" in sent[100]
    assert "Anthony Davis" in sent[101] and "OUT" in sent[101]
    assert 102 not in sent                                 # sem Premium não recebe o alerta das props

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

    prefs = {"bets": False, "my_injuries": True, "prop_injuries": False}
    assert client.put("/telegram/prefs", json=prefs).json()["prefs"] == prefs
    assert client.delete("/telegram/link").json()["linked"] is False

    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "")
    assert client.get("/telegram").json()["available"] is False
    assert client.post("/telegram/link").status_code == 503
