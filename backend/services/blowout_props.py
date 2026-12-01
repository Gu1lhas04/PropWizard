"""Risco de goleada aplicado às props.

Numa goleada os titulares jogam menos minutos no 4.º período, o que pesa
contra o OVER. Para cada prop junta:
- o risco de goleada do próximo jogo (services.game_analysis.blowout_risk);
- os minutos do jogador em goleadas desta época vs nos outros jogos, para
  se ver se ele é dos que vão para o banco (titulares) ou dos que ganham
  minutos (suplentes).
"""
import logging
from collections import defaultdict

from sqlalchemy.orm import Session

from models import Game, PlayerGameLog
from services.game_analysis import blowout_risk

logger = logging.getLogger(__name__)

BLOWOUT_MARGIN = 15
MIN_BLOWOUT_GAMES = 2   # com menos do que isto a comparação de minutos não diz nada


class BlowoutLookup:
    """Calcula o risco de cada jogo uma só vez e os minutos dos jogadores numa query."""

    def __init__(self, db: Session, player_ids: set[int]):
        self.db = db
        self._risk: dict[int, dict | None] = {}
        self._minutes = self._minutes_split(player_ids)

    def _minutes_split(self, player_ids: set[int]) -> dict[int, dict]:
        if not player_ids:
            return {}
        rows = (
            self.db.query(PlayerGameLog.player_id, PlayerGameLog.min, Game.home_score, Game.visitor_score)
            .join(Game, Game.nba_game_id == PlayerGameLog.game_id)
            .filter(
                PlayerGameLog.player_id.in_(player_ids),
                PlayerGameLog.min.isnot(None),
                Game.home_score.isnot(None),
                Game.visitor_score.isnot(None),
            )
            .all()
        )
        split: dict[int, dict[str, list[float]]] = defaultdict(lambda: {"blowout": [], "normal": []})
        for pid, minutes, hs, vs in rows:
            kind = "blowout" if abs(hs - vs) >= BLOWOUT_MARGIN else "normal"
            split[pid][kind].append(minutes)
        return split

    def _game_risk(self, game: Game) -> dict | None:
        if game.id not in self._risk:
            try:
                r = blowout_risk(self.db, game)
                self._risk[game.id] = {"risk_pct": r["blowout_risk_pct"], "risk_label": r["risk_label"]}
            except Exception:
                logger.warning("Risco de goleada indisponível para o jogo %s", game.id, exc_info=True)
                self._risk[game.id] = None
        return self._risk[game.id]

    def for_player(self, player_id: int, game: Game | None) -> dict | None:
        if game is None:
            return None
        risk = self._game_risk(game)
        if risk is None:
            return None
        out = {**risk, "minutes_normal": None, "minutes_blowout": None, "blowout_games": 0}
        split = self._minutes.get(player_id)
        if split and split["normal"]:
            out["minutes_normal"] = round(sum(split["normal"]) / len(split["normal"]), 1)
            out["blowout_games"] = len(split["blowout"])
            if len(split["blowout"]) >= MIN_BLOWOUT_GAMES:
                out["minutes_blowout"] = round(sum(split["blowout"]) / len(split["blowout"]), 1)
        return out
