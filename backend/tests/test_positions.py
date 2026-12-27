"""Posição PG/SG/SF/PF/C (services/positions.py)."""
from types import SimpleNamespace

import pytest

from services.positions import estimate, position_of


@pytest.mark.parametrize("nba,height,expected", [
    ("Guard", 185, "PG"), ("Guard", 196, "SG"), ("Guard", None, "SG"),
    ("Forward", 201, "SF"), ("Forward", 208, "PF"), ("Forward", None, "SF"),
    ("Guard-Forward", 198, "SG"), ("Forward-Guard", 201, "SF"),
    ("Forward-Center", 208, "PF"), ("Center-Forward", 211, "C"), ("Center", 213, "C"),
    ("G", 185, "PG"), ("F", None, "SF"), ("C", None, "C"), ("PF", None, "PF"),
    ("", 200, None), (None, None, None),
])
def test_estimativa(nba, height, expected):
    assert estimate(nba, height) == expected


def test_rotowire_tem_prioridade():
    p = SimpleNamespace(position="Guard", height_cm=185, position_detail="SG")
    assert position_of(p) == "SG"
    p.position_detail = None
    assert position_of(p) == "PG"
    assert position_of(None) is None
