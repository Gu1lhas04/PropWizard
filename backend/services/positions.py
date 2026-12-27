"""Posição do jogador no formato PG / SG / SF / PF / C, para toda a app.

A NBA só dá Guard / Forward / Center (às vezes Guard-Forward, Forward-Center…).
Ordem de preferência:
1. a posição dos lineups da Rotowire (Player.position_detail), quando existe;
2. uma estimativa a partir da posição da NBA e da altura:
   - Guard: abaixo de 1,93 m (6'4") → PG, senão SG
   - Forward: 2,06 m (6'9") ou mais → PF, senão SF
   - Guard-Forward → SG, Forward-Guard → SF, Forward-Center → PF,
     Center / Center-Forward → C
   Sem altura: Guard → SG, Forward → SF (as mais comuns).
"""
from models import Player

DETAILED = ("PG", "SG", "SF", "PF", "C")
PG_MAX_CM = 193
PF_MIN_CM = 206

_BY_NBA = {
    "guard-forward": "SG",
    "forward-guard": "SF",
    "forward-center": "PF",
    "center-forward": "C",
    "center": "C",
    "c": "C",
}


def estimate(nba_position: str | None, height_cm: float | None) -> str | None:
    pos = (nba_position or "").strip().lower()
    if not pos:
        return None
    if pos.upper() in DETAILED:
        return pos.upper()
    if pos in _BY_NBA:
        return _BY_NBA[pos]
    if pos in ("guard", "g"):
        return "PG" if height_cm and height_cm < PG_MAX_CM else "SG"
    if pos in ("forward", "f"):
        return "PF" if height_cm and height_cm >= PF_MIN_CM else "SF"
    return None


def position_of(player: Player | None) -> str | None:
    """PG / SG / SF / PF / C, ou None se não houver nenhuma informação."""
    if player is None:
        return None
    if player.position_detail in DETAILED:
        return player.position_detail
    return estimate(player.position, player.height_cm)
