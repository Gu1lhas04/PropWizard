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
    from nba_api.stats.endpoints import playergamelog

    from cache import cache_get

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


def test_com_alguns_jogos_continua_a_carregar_ate_o_worker_confirmar(client, db, lebron, monkeypatch):
    """Jogador com 1 jogo do resumo diário: o site tem de continuar a pedir até ter a época toda."""
    from datetime import datetime

    from nba_api.stats.endpoints import playergamelog

    db.add(models.PlayerGameLog(player_id=2544, game_id="0022600001", game_date=datetime(2026, 11, 20),
                                pts=30, ast=8, reb=7, stl=1, blk=1, tov=2, min=35.0, fg3m=2,
                                pts_ast=38, pts_reb=37, ast_reb=15, pts_ast_reb=45))
    db.commit()
    monkeypatch.setattr(playergamelog, "PlayerGameLog", _empty_gamelog())
    monkeypatch.setattr("time.sleep", lambda s: None)

    first = client.get("/stats/player/2544/history").json()
    assert len(first["history"]) == 1 and first["fetching"] is True
    worker.process_nba_requests()
    assert client.get("/stats/player/2544/history").json()["fetching"] is False


def test_backfill_completa_os_jogadores_com_menos_jogos(db, monkeypatch):
    from services.nba_stats import NBAStatsService as S

    db.add(models.Team(id=1, name="A"))
    for pid in (1, 2, 3):
        db.add(models.Player(id=pid, name=f"P{pid}", team_id=1))
    db.add(models.Player(id=4, name="Sem equipa"))
    db.commit()
    seen = []
    monkeypatch.setattr(S, "update_player_gamelog", lambda self, pid, force=False: seen.append(pid) or True)
    monkeypatch.setattr(worker, "BACKFILL_PLAYERS_PER_RUN", 2)

    worker.backfill_player_gamelogs()
    worker.backfill_player_gamelogs()
    assert seen == [1, 2, 3]   # 2 + 1, sem repetir, sem o jogador sem equipa
