"""Acesso aos dados ao vivo da NBA (placar, boxscore, play-by-play) via Redis.

Regra: as rotas da API nunca chamam o nba_api diretamente para estes dados —
usam estas funções. O worker (`worker.py`) mantém a cache quente durante os
jogos, por isso os pedidos dos utilizadores quase nunca vão à NBA.
"""
import logging
import re

from cache import cache_get, get_or_fetch, refresh
from clients.nba_proxy import nba_api_kwargs

logger = logging.getLogger(__name__)

SCOREBOARD_TTL = 15          # s — o worker atualiza a cada 10s
LIVE_TTL = 20                # s — jogos a decorrer
FINAL_TTL = 6 * 3600         # jogos terminados quase não mudam
NOT_STARTED_TTL = 60         # jogo ainda sem dados: não insistir a cada pedido
HISTORIC_TTL = 24 * 3600     # playbyplayv2 de jogos antigos

_GAME_ID_RE = re.compile(r"^\d{10}$")
_UNAVAILABLE = {"_unavailable": True}


class LiveDataUnavailable(ValueError):
    """A NBA ainda não tem dados para este jogo (ex: não começou)."""


def is_valid_game_id(game_id: str) -> bool:
    return bool(_GAME_ID_RE.match(game_id or ""))


def _game_ttl(data: dict) -> int:
    if data.get("_unavailable"):
        return NOT_STARTED_TTL
    status = (data.get("game") or {}).get("gameStatus", 1)
    return FINAL_TTL if status == 3 else LIVE_TTL


def _unwrap(data: dict, game_id: str) -> dict:
    if data.get("_unavailable"):
        raise LiveDataUnavailable(f"Sem dados ao vivo para o jogo {game_id}")
    return data


# --- fetchers (as únicas funções que falam com a NBA) ------------------------

def _fetch_scoreboard() -> dict:
    from nba_api.live.nba.endpoints import scoreboard
    return scoreboard.ScoreBoard().get_dict()


def _fetch_boxscore(game_id: str) -> dict:
    from nba_api.live.nba.endpoints import boxscore
    try:
        return boxscore.BoxScore(game_id=game_id).get_dict()
    except ValueError:
        # A Live API devolve corpo vazio para jogos que ainda não começaram
        return dict(_UNAVAILABLE)


def _fetch_playbyplay(game_id: str) -> dict:
    from nba_api.live.nba.endpoints import playbyplay
    try:
        return playbyplay.PlayByPlay(game_id=game_id).get_dict()
    except ValueError:
        return dict(_UNAVAILABLE)


def _fetch_playbyplay_v2(game_id: str) -> dict:
    from nba_api.stats.endpoints import playbyplayv2
    return playbyplayv2.PlayByPlayV2(game_id=game_id, timeout=15, **nba_api_kwargs()).get_dict()


# --- API pública -------------------------------------------------------------

def get_scoreboard() -> dict:
    return get_or_fetch("nba:scoreboard", _fetch_scoreboard, SCOREBOARD_TTL)


def get_boxscore(game_id: str) -> dict:
    data = get_or_fetch(f"nba:boxscore:{game_id}", lambda: _fetch_boxscore(game_id), _game_ttl)
    return _unwrap(data, game_id)


def get_playbyplay(game_id: str) -> dict:
    data = get_or_fetch(f"nba:pbp:{game_id}", lambda: _fetch_playbyplay(game_id), _game_ttl)
    return _unwrap(data, game_id)


def get_playbyplay_v2(game_id: str) -> dict:
    """Jogos antigos (stats.nba.com): só da cache; se faltar, pede ao worker."""
    data = cache_get(f"nba:pbpv2:{game_id}")
    if data is None:
        import nba_requests
        nba_requests.request("pbp_v2", game_id=game_id)
        raise LiveDataUnavailable(f"Play-by-play do jogo {game_id} a carregar")
    return data


def refresh_playbyplay_v2(game_id: str) -> dict:
    return refresh(f"nba:pbpv2:{game_id}", lambda: _fetch_playbyplay_v2(game_id), HISTORIC_TTL)


# --- usado pelo worker -------------------------------------------------------

def refresh_scoreboard() -> dict:
    return refresh("nba:scoreboard", _fetch_scoreboard, SCOREBOARD_TTL)


def refresh_game(game_id: str) -> None:
    refresh(f"nba:boxscore:{game_id}", lambda: _fetch_boxscore(game_id), _game_ttl)
    refresh(f"nba:pbp:{game_id}", lambda: _fetch_playbyplay(game_id), _game_ttl)
