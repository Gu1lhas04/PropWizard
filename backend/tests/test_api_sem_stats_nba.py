"""A API nunca pode chamar o stats.nba.com (bloqueia servidores na cloud).
Só o worker o faz, através da fila de pedidos."""
import pytest

import nba_requests
from tests.test_snapshots import LIVE_GAME, OLD_GAME  # noqa: F401  (fixtures mundo/mundo_stats)
from tests.test_snapshots import mundo, mundo_stats  # noqa: F401


@pytest.fixture
def stats_nba_calls(monkeypatch):
    """Regista qualquer chamada a endpoints do stats.nba.com."""
    import curl_cffi.requests
    from nba_api.stats.endpoints import leaguedashptstats, playbyplayv2, playergamelog, scoreboardv2

    calls = []

    def recorder(name):
        def _call(*args, **kwargs):
            calls.append((name, kwargs))
            raise RuntimeError("stats.nba.com bloqueado")
        return _call

    monkeypatch.setattr(scoreboardv2, "ScoreboardV2", recorder("scoreboardv2"))
    monkeypatch.setattr(playergamelog, "PlayerGameLog", recorder("playergamelog"))
    monkeypatch.setattr(leaguedashptstats, "LeagueDashPtStats", recorder("leaguedashptstats"))
    monkeypatch.setattr(playbyplayv2, "PlayByPlayV2", recorder("playbyplayv2"))
    monkeypatch.setattr(curl_cffi.requests, "get", recorder("shotchartdetail"))
    return calls


URLS = [
    "/games/?date_str=2026-01-05",
    "/games/",
    f"/games/{OLD_GAME}/playbyplay",
    "/stats/player/2544/history",
    "/stats/player/2544/shot-zones",
    "/stats/player/2544/opponent-defensive-zones",
]


def test_api_nunca_chama_stats_nba(client, mundo_stats, stats_nba_calls):
    for url in URLS:
        client.get(url)
    assert stats_nba_calls == []
    assert nba_requests.pending() >= 5   # pedidos ficaram para o worker


def test_worker_trata_os_pedidos(client, mundo_stats, stats_nba_calls):
    import worker
    for url in URLS:
        client.get(url)
    from cache import cache_get
    while worker.process_nba_requests() or nba_requests.pending():
        pass
    called = {name for name, _ in stats_nba_calls}
    assert {"scoreboardv2", "shotchartdetail"} <= called
    assert cache_get(f"nba:pbpv2:{OLD_GAME}") is not None   # o worker guardou o play-by-play antigo
    assert nba_requests.pending() == 0


def test_pedidos_iguais_nao_se_repetem(fake_redis):
    assert nba_requests.request("shot_zones", player_id=1) is True
    assert nba_requests.request("shot_zones", player_id=1) is False
    assert nba_requests.request("shot_zones", player_id=2) is True
    assert nba_requests.pending() == 2


def test_proxy_usado_no_worker(client, mundo_stats, stats_nba_calls, monkeypatch):
    import worker
    monkeypatch.setenv("NBA_PROXY_URL", "http://user:pass@proxy.exemplo:8000")
    client.get("/games/?date_str=2026-01-05")
    client.get("/stats/player/2544/shot-zones")
    worker.process_nba_requests()
    by_name = dict(stats_nba_calls)
    assert by_name["scoreboardv2"]["proxy"] == "http://user:pass@proxy.exemplo:8000"
    assert by_name["shotchartdetail"]["proxies"]["https"] == "http://user:pass@proxy.exemplo:8000"


def test_tracking_stats_vem_do_redis(fake_redis):
    from services.tracking_stats import TrackingStatsService, _cache_key
    from cache import cache_set
    cache_set(_cache_key("Passing"), [{"PLAYER_ID": 2544, "POTENTIAL_AST": 12.5, "AST": 8.0, "AST_TO_PASS_PCT": 0.1}], 60)
    stats = TrackingStatsService().get_player_tracking_stats(2544)
    assert stats["potential_ast"] == 12.5
    assert TrackingStatsService().get_player_tracking_stats(1) == {}
