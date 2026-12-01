"""Projeção própria do jogador para uma prop.

    projeção = minutos previstos × produção por minuto × fator do adversário

- Minutos: 50% últimos 5 jogos, 30% últimos 10, 20% época (como o Rotation
  Predictor), ajustados ao risco de goleada quando o jogador joga menos (ou
  mais) nas goleadas desta época.
- Produção por minuto: 60% últimos 10 jogos, 40% época.
- Adversário: o que concede à posição do jogador nesse mercado face à média
  da liga (ranking por posição), a meio caminho de 1 (a amostra é curta) e
  limitado a ±15%.
- Probabilidade de over/under: distribuição normal à volta da projeção, com o
  desvio-padrão do jogador nesse mercado nos últimos 20 jogos (no mínimo a raiz
  da projeção: são contagens, variam pelo menos isso). Depois é misturada a meias
  com a probabilidade das casas (odds sem margem): um modelo simples sozinho fica
  confiante demais e prometeria valor que não existe.
"""
import math
from statistics import pstdev

LAST_SHORT, LAST_MID = 5, 10
MIN_GAMES = 5
OPP_WEIGHT = 0.5
OPP_CAP = 0.15
BLOWOUT_MAX_CHANCE = 0.4     # um risco de goleada "100%" não é certeza; no máximo 40% de hipótese
MIN_SD = 1.0
MARKET_WEIGHT = 0.5


def _avg(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _dedup(logs: list) -> list:
    """Um registo por jogo (já vêm do mais recente para o mais antigo), só jogos com minutos."""
    seen, out = set(), []
    for log in logs:
        if not log.min or log.game_id in seen:
            continue
        seen.add(log.game_id)
        out.append(log)
    return out


def predicted_minutes(logs: list) -> float:
    mins = [log.min for log in logs]
    return _avg(mins[:LAST_SHORT]) * 0.5 + _avg(mins[:LAST_MID]) * 0.3 + _avg(mins) * 0.2


def _per_minute(logs: list, column: str) -> float:
    def rate(subset):
        total_min = sum(log.min for log in subset)
        return sum(getattr(log, column) or 0 for log in subset) / total_min if total_min else 0.0
    return rate(logs[:LAST_MID]) * 0.6 + rate(logs) * 0.4


def opponent_factor(dvp_value: float | None, league_avg: float | None) -> float:
    if not dvp_value or not league_avg:
        return 1.0
    raw = dvp_value / league_avg
    shrunk = 1 + OPP_WEIGHT * (raw - 1)
    return max(1 - OPP_CAP, min(1 + OPP_CAP, shrunk))


def blowout_minutes_factor(blowout: dict | None) -> float:
    """Minutos esperados face aos normais, dado o risco de goleada e o que o jogador
    costuma jogar nas goleadas (titulares descem, suplentes sobem)."""
    if not blowout or not blowout.get("minutes_blowout") or not blowout.get("minutes_normal"):
        return 1.0
    chance = min(blowout["risk_pct"] / 100, 1.0) * BLOWOUT_MAX_CHANCE
    ratio = blowout["minutes_blowout"] / blowout["minutes_normal"]
    return (1 - chance) + chance * ratio


def _normal_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def project(logs: list, column: str, line: float | None, *, opp_factor: float = 1.0,
            blowout: dict | None = None, over_odds: float | None = None,
            under_odds: float | None = None) -> dict | None:
    """Projeção para uma prop, ou None com menos de MIN_GAMES jogos."""
    logs = _dedup(logs)
    if len(logs) < MIN_GAMES:
        return None
    minutes = predicted_minutes(logs) * blowout_minutes_factor(blowout)
    value = minutes * _per_minute(logs, column) * opp_factor
    out = {
        "value": round(value, 1),
        "minutes": round(minutes, 1),
        "opp_factor": round(opp_factor, 3),
        "edge": None, "p_over": None, "p_under": None, "ev_over": None, "ev_under": None,
    }
    if line is None:
        return out
    sd = max(pstdev([getattr(log, column) or 0 for log in logs[:20]]), math.sqrt(max(value, 0)), MIN_SD)
    p_over = 1 - _normal_cdf((line - value) / sd)
    if over_odds and under_odds:
        market = (1 / over_odds) / (1 / over_odds + 1 / under_odds)
        p_over = (1 - MARKET_WEIGHT) * p_over + MARKET_WEIGHT * market
    out.update({
        "edge": round(value - line, 1),
        "p_over": round(p_over, 3),
        "p_under": round(1 - p_over, 3),
        # valor esperado por unidade apostada: probabilidade × odd − 1
        "ev_over": round(p_over * over_odds - 1, 3) if over_odds else None,
        "ev_under": round((1 - p_over) * under_odds - 1, 3) if under_odds else None,
    })
    return out
