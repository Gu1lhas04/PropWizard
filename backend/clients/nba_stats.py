"""Pedidos diretos ao stats.nba.com (fora do nba_api).

O stats.nba.com está atrás do Cloudflare e verifica a impressão digital TLS;
o curl_cffi imita o handshake do Chrome.
"""
from clients.nba_proxy import requests_proxies
from services.season import current_season

SHOTCHART_URL = "https://stats.nba.com/stats/shotchartdetail"

HEADERS = {
    "Referer": "https://www.nba.com/",
    "Origin": "https://www.nba.com",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "x-nba-stats-origin": "stats",
    "x-nba-stats-token": "true",
}


def fetch_shotchart(player_id: int = 0, opponent_team_id: int = 0) -> dict:
    """ShotChartDetail da época: de um jogador, ou de todos os lançamentos contra uma equipa."""
    try:
        from curl_cffi import requests as http
    except ImportError:  # pragma: no cover
        import requests as http  # fallback (provavelmente bloqueado)

    params = {
        "PlayerID": player_id,
        "TeamID": 0,
        "OpponentTeamID": opponent_team_id,
        "Season": current_season(),
        "SeasonType": "Regular Season",
        "ContextMeasure": "FGA",
        "LeagueID": "00",
        "Month": 0,
        "Period": 0,
        "LastNGamesNullable": 0,
        "RangeType": 0,
        "StartRange": 0,
        "EndRange": 0,
    }
    resp = http.get(SHOTCHART_URL, params=params, headers=HEADERS, impersonate="chrome110", timeout=20,
                    proxies=requests_proxies())
    resp.raise_for_status()
    return resp.json()
