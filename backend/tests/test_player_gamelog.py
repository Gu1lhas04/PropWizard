import pandas as pd
import pytest

import models
import worker
from services.nba_stats import NBAStatsService


@pytest.fixture
def lebron(db):
    db.add(models.Player(id=2544, name="LeBron James"))
    db.commit()


def _empty_gamelog():
    class Empty:
        def __init__(self, *a, **kw):
            pass

        def get_data_frames(self):
            return [pd.DataFrame()]
    return Empty


def test_worker_volta_a_tentar_depois_de_timeout(lebron, monkeypatch):
    """O stats.nba.com falha de forma intermitente: uma falha não pode bloquear o jogador."""
    from nba_api.stats.endpoints import playergamelog

    calls = []

    def flaky(*a, **kw):
        calls.append(1)
        if len(calls) < 3:
            raise TimeoutError("Read timed out")
        return _empty_gamelog()()

    monkeypatch.setattr(playergamelog, "PlayerGameLog", flaky)
    monkeypatch.setattr("time.sleep", lambda s: None)

    worker._handle_player_gamelog(2544)
    assert len(calls) == 3


def test_falha_nao_bloqueia_novo_pedido(db, lebron, monkeypatch):
    from cache import cache_get
    from nba_api.stats.endpoints import playergamelog

    def boom(*a, **kw):
        raise TimeoutError("Read timed out")

    monkeypatch.setattr(playergamelog, "PlayerGameLog", boom)
    monkeypatch.setattr("time.sleep", lambda s: None)
    assert NBAStatsService(db).update_player_gamelog(2544) is False
    assert cache_get("gamelog_attempted:2544") is None


def test_jogador_sem_jogos_nao_fica_a_carregar(client, lebron, monkeypatch):
    """Sem jogos esta época (ex: lesionado): depois de o worker confirmar, 'fetching' passa a False."""
    from nba_api.stats.endpoints import playergamelog

    monkeypatch.setattr(playergamelog, "PlayerGameLog", _empty_gamelog())
    monkeypatch.setattr("time.sleep", lambda s: None)

    assert client.get("/stats/player/2544/history").json()["fetching"] is True
    worker.process_nba_requests()
    assert client.get("/stats/player/2544/history").json()["fetching"] is False


def test_falha_abre_ligacao_nova(db, lebron, monkeypatch):
    """Depois de um timeout, a sessão partilhada do nba_api é descartada."""
    from nba_api.stats.endpoints import playergamelog
    from nba_api.stats.library.http import NBAStatsHTTP

    old = NBAStatsHTTP.get_session()

    def boom(*a, **kw):
        raise TimeoutError("Read timed out")

    monkeypatch.setattr(playergamelog, "PlayerGameLog", boom)
    monkeypatch.setattr("time.sleep", lambda s: None)
    NBAStatsService(db).update_player_gamelog(2544)
    assert NBAStatsHTTP.get_session() is not old
