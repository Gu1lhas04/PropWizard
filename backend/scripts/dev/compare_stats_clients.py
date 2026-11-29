"""Compara o nba_api e o curl_cffi (a imitar o Chrome) no stats.nba.com.

Uso (no container): python -m scripts.dev.compare_stats_clients [player_id]
"""
import sys
import time

from curl_cffi import requests as http
from nba_api.stats.endpoints import playergamelog

from services.season import current_season

PLAYER_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 2544
HEADERS = {
    "Referer": "https://www.nba.com/",
    "Origin": "https://www.nba.com",
    "x-nba-stats-origin": "stats",
    "x-nba-stats-token": "true",
    "Accept": "application/json, text/plain, */*",
}
PARAMS = {"PlayerID": PLAYER_ID, "Season": current_season(), "SeasonType": "Regular Season", "LeagueID": "00"}

for _ in range(3):
    start = time.time()
    try:
        playergamelog.PlayerGameLog(player_id=PLAYER_ID, season=current_season(), timeout=15).get_data_frames()
        a = "ok"
    except Exception as e:
        a = type(e).__name__
    t1 = round(time.time() - start, 1)

    start = time.time()
    try:
        resp = http.get("https://stats.nba.com/stats/playergamelog", params=PARAMS, headers=HEADERS,
                        impersonate="chrome110", timeout=15)
        rows = resp.json()["resultSets"][0]["rowSet"]
        b = f"{resp.status_code} {len(rows)} jogos"
    except Exception as e:
        b = type(e).__name__
    print(f"nba_api: {a} {t1}s | curl_cffi: {b} {round(time.time() - start, 1)}s")
