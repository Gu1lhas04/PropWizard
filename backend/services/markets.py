"""Mercados de props suportados (única fonte de verdade).

market_key (ex: 'player_points') -> coluna do PlayerGameLog e etiqueta curta.
"""
STAT_MAP = {
    "player_points": {"key": "pts", "label": "PTS"},
    "player_rebounds": {"key": "reb", "label": "REB"},
    "player_assists": {"key": "ast", "label": "AST"},
    "player_threes": {"key": "fg3m", "label": "3PM"},
    "player_blocks": {"key": "blk", "label": "BLK"},
    "player_steals": {"key": "stl", "label": "STL"},
    "player_points_rebounds_assists": {"key": "pts_ast_reb", "label": "PTS+AST+REB"},
    "player_points_assists": {"key": "pts_ast", "label": "PTS+AST"},
    "player_points_rebounds": {"key": "pts_reb", "label": "PTS+REB"},
    "player_rebounds_assists": {"key": "ast_reb", "label": "REB+AST"},
}

# market_key -> coluna do gamelog (usado na avaliação de apostas)
MARKET_TO_COLUMN = {market: info["key"] for market, info in STAT_MAP.items()}
