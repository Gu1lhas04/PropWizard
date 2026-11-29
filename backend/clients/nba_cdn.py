"""Download do calendário da época no cdn.nba.com.

O CDN passou a recusar (403) pedidos que não parecem de um browser, mesmo
com User-Agent; o curl_cffi imita o handshake TLS do Chrome.
"""
CDN_SCHEDULE_URL = "https://cdn.nba.com/static/json/staticData/scheduleLeagueV2_1.json"


def fetch_cdn_schedule(timeout: int = 30) -> dict:
    from curl_cffi import requests as http

    resp = http.get(
        CDN_SCHEDULE_URL,
        impersonate="chrome110",
        headers={"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com"},
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()
