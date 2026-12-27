from datetime import date, datetime

import pytest

from services.season import current_season, current_season_dates


@pytest.mark.parametrize("today,expected", [
    (date(2026, 11, 29), "2026-27"),
    (date(2026, 10, 1), "2026-27"),
    (date(2026, 9, 30), "2025-26"),
    (date(2027, 4, 10), "2026-27"),
    (date(2099, 12, 31), "2099-00"),
])
def test_epoca_atual(today, expected, monkeypatch):
    monkeypatch.delenv("NBA_SEASON", raising=False)
    assert current_season(today) == expected


def test_epoca_forcada(monkeypatch):
    monkeypatch.setenv("NBA_SEASON", "2025-26")
    assert current_season(date(2026, 11, 29)) == "2025-26"


def test_datas_da_epoca(monkeypatch):
    monkeypatch.delenv("NBA_SEASON", raising=False)
    assert current_season_dates(date(2026, 11, 29)) == (datetime(2026, 10, 20), datetime(2027, 4, 15))


def test_pedidos_usam_a_epoca_atual(client, monkeypatch):
    """O ShotChartDetail e os gamelogs pedem a época atual, não uma fixa."""
    import curl_cffi.requests

    from clients import nba_stats

    monkeypatch.setenv("NBA_SEASON", "2031-32")
    seen = {}

    class R:
        def raise_for_status(self): pass
        def json(self): return {"resultSets": [{"headers": [], "rowSet": []}]}

    monkeypatch.setattr(curl_cffi.requests, "get", lambda url, params=None, **kw: seen.update(params) or R())
    nba_stats.fetch_shotchart(player_id=1)
    assert seen["Season"] == "2031-32"
