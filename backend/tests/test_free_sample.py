"""Amostra grátis da análise de props (utilizadores sem Premium)."""
import models
from routers.props import FREE_SAMPLE_SIZE, PropAnalysis, free_sample


def _prop(pid, market="player_points", hit=0.5, team=1):
    return PropAnalysis(
        player_id=pid, player_name=f"P{pid}", player_image=None, team_id=team, team_name="T", team_image=None,
        market_key=market, stat_label="PTS", line=10.5, hit_rate=hit, hits=5, under_hit_rate=1 - hit,
        under_hits=5, total_games=10, player_avg=10.0, over_odds=1.9, under_odds=1.9,
        offers=[{"bookmaker": "Leon", "line": 10.5, "over_odds": 1.9, "under_odds": 1.9}],
    )


PROPS = [_prop(i, hit=i / 20) for i in range(1, 21)]


def test_amostra_e_fixa_no_dia_e_muda_de_dia():
    a = free_sample(PROPS, day="2026-12-01")
    b = free_sample(list(reversed(PROPS)), day="2026-12-01")
    c = free_sample(PROPS, day="2026-12-02")

    ids = lambda s: [p.player_id for p in s]  # noqa: E731
    assert len(a) == FREE_SAMPLE_SIZE
    assert ids(a) == ids(b)                   # a ordem de entrada não interessa
    assert ids(a) != ids(c)                   # outro dia, outra amostra


def test_amostra_nao_e_o_topo_e_esconde_a_comparacao():
    # em vários dias, a amostra não pode ser sempre as de maior taxa de acerto
    top = {p.player_id for p in sorted(PROPS, key=lambda p: -p.hit_rate)[:FREE_SAMPLE_SIZE]}
    days = [f"2026-12-{d:02d}" for d in range(1, 11)]
    assert any({p.player_id for p in free_sample(PROPS, day=d)} != top for d in days)

    for p in free_sample(PROPS, day="2026-12-01"):
        assert p.is_sample and p.offers == []


def test_endpoint_free_recebe_3_e_premium_recebe_tudo(client, db, make_user, login):
    db.add(models.Team(id=1, name="Lakers"))
    for i in range(1, 8):
        db.add(models.Player(id=i, name=f"Jogador {i}", team_id=1))
        db.add(models.PlayerProp(player_name=f"Jogador {i}", player_id=i, market_key="player_points",
                                 line=10.5, over_odds=1.9, under_odds=1.9))
    db.commit()

    login(make_user(tier="free"))
    free = client.get("/props/analysis").json()
    assert len(free) == FREE_SAMPLE_SIZE and all(p["is_sample"] for p in free)
    # o filtro de equipa aplica-se à amostra (não dá acesso a mais props)
    assert len(client.get("/props/analysis?team_id=1").json()) == FREE_SAMPLE_SIZE
    assert client.get("/props/analysis?team_id=2").json() == []

    login(make_user(tier="premium"))
    full = client.get("/props/analysis").json()
    assert len(full) == 7 and not any(p["is_sample"] for p in full)
