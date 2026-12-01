"""Cliente do pt-odds-api (o outro projeto, com os scrapers das casas de apostas).

Só o worker o usa. GET /nba/props devolve uma lista de props, uma por
(casa, jogo, jogador, mercado, linha):

    {"bookmaker": "leon", "home_team": "Cleveland Cavaliers", "away_team": "Indiana Pacers",
     "kickoff": "2026-12-02T00:00:00", "player": "Donovan Mitchell",
     "market": "player_points", "line": 26.5, "over": 1.87, "under": 1.77}
"""
import logging

import requests

import config

logger = logging.getLogger(__name__)

# A primeira chamada depois de a cache do pt-odds-api expirar vai às casas
# (um pedido por jogo na Leon + o Chromium da 22Bet) — pode demorar ~30s.
TIMEOUT_SECONDS = 120


class PtOddsUnavailable(RuntimeError):
    pass


def fetch_nba_props() -> list[dict]:
    if not config.PT_ODDS_URL:
        raise PtOddsUnavailable("PT_ODDS_URL não está definido")
    try:
        response = requests.get(f"{config.PT_ODDS_URL}/nba/props", timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        body = response.json()
    except (requests.RequestException, ValueError) as e:
        raise PtOddsUnavailable(str(e)) from e
    for bookmaker, error in (body.get("errors") or {}).items():
        logger.warning("pt-odds-api: a casa %s falhou (%s)", bookmaker, error)
    return body.get("props") or []
