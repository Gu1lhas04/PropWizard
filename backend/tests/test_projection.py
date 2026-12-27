"""Projeção própria do jogador (services/projection.py)."""
from datetime import datetime
from types import SimpleNamespace

import pytest

from services.projection import blowout_minutes_factor, opponent_factor, project


def _logs(pts, mins=None):
    mins = mins or [30.0] * len(pts)
    # do mais recente para o mais antigo, como vêm da BD
    return [SimpleNamespace(game_id=f"G{i}", min=m, pts=p) for i, (p, m) in enumerate(zip(pts, mins, strict=True))]


def test_minutos_vezes_producao_por_minuto():
    # 30 min por jogo, 1 ponto por minuto → 30
    proj = project(_logs([30] * 10), "pts", 27.5, over_odds=1.9, under_odds=1.9)
    assert proj["value"] == 30.0 and proj["minutes"] == 30.0 and proj["edge"] == 2.5
    # modelo (~67% com desvio mínimo √30) misturado a meias com o mercado (50%)
    assert 0.55 < proj["p_over"] < 0.65
    assert proj["ev_over"] == pytest.approx(proj["p_over"] * 1.9 - 1, abs=0.002)


def test_forma_recente_pesa_mais():
    # mesma média na época (30), mas os últimos 10 jogos pesam 60%
    recente = project(_logs([40] * 10 + [20] * 10), "pts", None)
    antiga = project(_logs([20] * 10 + [40] * 10), "pts", None)
    assert (recente["value"], antiga["value"]) == (36.0, 24.0)


def test_jogos_repetidos_e_sem_minutos_nao_contam():
    logs = [*_logs([30] * 6), SimpleNamespace(game_id="G0", min=30, pts=99), SimpleNamespace(game_id="X", min=0, pts=0)]
    assert project(logs, "pts", None)["value"] == 30.0
    assert project(_logs([30] * 4), "pts", None) is None      # menos de 5 jogos


def test_fator_do_adversario_atenuado_e_limitado():
    assert opponent_factor(None, 20) == 1.0
    assert opponent_factor(22, 20) == pytest.approx(1.05)     # +10% concedido → +5%
    assert opponent_factor(40, 20) == 1.15                    # limitado a +15%
    assert opponent_factor(10, 20) == 0.85


def test_goleada_tira_minutos_a_titulares():
    titular = {"risk_pct": 100, "minutes_normal": 36, "minutes_blowout": 27}
    assert blowout_minutes_factor(titular) == pytest.approx(0.6 + 0.4 * 0.75)
    assert blowout_minutes_factor({"risk_pct": 50, "minutes_normal": 36, "minutes_blowout": None}) == 1.0
    proj = project(_logs([30] * 10), "pts", None, blowout=titular)
    assert proj["minutes"] == 27.0 and proj["value"] == 27.0


def test_analysis_e_historico_trazem_a_projecao(client, db, make_user, login):
    import models
    db.add(models.Team(id=1, name="Los Angeles Lakers"))
    db.add(models.Player(id=10, name="LeBron James", team_id=1))
    for i in range(10):
        db.add(models.PlayerGameLog(player_id=10, game_id=f"G{i}", game_date=datetime(2026, 11, 20 - i), pts=25, min=35))
    db.add(models.PlayerProp(player_name="LeBron James", player_id=10, market_key="player_points",
                             line=24.5, over_odds=1.9, under_odds=1.9))
    db.commit()

    login(make_user(tier="premium"))
    prop = client.get("/props/analysis").json()[0]
    assert prop["projection"]["value"] == 25.0 and prop["projection"]["edge"] == 0.5

    line = client.get("/stats/player/10/history").json()["prop_lines"]["player_points"]
    assert line["projection"]["value"] == 25.0


def test_probabilidade_sem_odds_e_so_o_modelo():
    proj = project(_logs([30] * 10), "pts", 27.5)
    assert proj["p_over"] > 0.65 and proj["ev_over"] is None
