"""Classificação, defesa das equipas e defesa por posição (DvP).

Tudo calculado a partir dos jogos e gamelogs da época atual que já estão na
BD (o worker mantém-nos atualizados) — sem pedidos extra à NBA.

Nos rankings, 1º = a equipa que MAIS concede (o que interessa para OVER).
"""
from collections import defaultdict

from sqlalchemy import or_
from sqlalchemy.orm import Session

from cache import cache_get, cache_set
from models import Game, Player, PlayerGameLog, Team
from services.errors import ServiceError
from services.season import current_season, current_season_dates

CACHE_TTL = 10 * 60

EAST = {"ATL", "BOS", "BKN", "CHA", "CHI", "CLE", "DET", "IND", "MIA", "MIL", "NYK", "ORL", "PHI", "TOR", "WAS"}
WEST = {"DAL", "DEN", "GSW", "HOU", "LAC", "LAL", "MEM", "MIN", "NOP", "OKC", "PHX", "POR", "SAC", "SAS", "UTA"}

STATS = ("pts", "reb", "ast", "fg3m", "stl", "blk")
DETAILED_POSITIONS = ("PG", "SG", "SF", "PF", "C")
GROUP_POSITIONS = {"G": ("PG", "SG"), "F": ("SF", "PF")}
NBA_GROUP = {"Guard": "G", "Forward": "F", "Center": "C"}


# ── Equipas ──────────────────────────────────────────────────────────────────

def _team_meta(db: Session) -> dict[int, dict]:
    """team_id -> {id, name, image, abbr, conference} (abreviatura pelos dados estáticos da NBA)."""
    from nba_api.stats.static import teams as nba_teams_static
    abbr_by_name = {t["full_name"].lower(): t["abbreviation"] for t in nba_teams_static.get_teams()}
    meta = {}
    for team in db.query(Team).all():
        abbr = abbr_by_name.get((team.name or "").lower())
        if not abbr:
            continue   # equipas que não são da NBA (ex: jogos de exibição)
        meta[team.id] = {
            "id": team.id,
            "name": team.name,
            "image": team.image,
            "abbr": abbr,
            "conference": "East" if abbr in EAST else "West",
        }
    return meta


def _season_games(db: Session) -> list[Game]:
    season_start, _ = current_season_dates()
    return (
        db.query(Game)
        .filter(
            Game.status == "Final",
            Game.home_score.isnot(None),
            Game.visitor_score.isnot(None),
            Game.game_date >= season_start,
        )
        .order_by(Game.game_date.asc())
        .all()
    )


def _cached(key: str, compute):
    value = cache_get(key)
    if value is None:
        value = compute()
        cache_set(key, value, CACHE_TTL)
    return value


# ── Classificação ────────────────────────────────────────────────────────────

def _record(results: list[str]) -> str:
    return f"{results.count('W')}-{results.count('L')}"


def _streak(results: list[str]) -> str:
    if not results:
        return "-"
    last, n = results[-1], 0
    for r in reversed(results):
        if r != last:
            break
        n += 1
    return f"{last}{n}"


def _compute_standings(db: Session) -> dict:
    meta = _team_meta(db)
    results = defaultdict(list)            # team_id -> ["W", "L", ...] por ordem de data
    home = defaultdict(list)
    away = defaultdict(list)
    for g in _season_games(db):
        if g.home_score == g.visitor_score:
            continue
        home_won = g.home_score > g.visitor_score
        results[g.home_team_id].append("W" if home_won else "L")
        results[g.visitor_team_id].append("L" if home_won else "W")
        home[g.home_team_id].append("W" if home_won else "L")
        away[g.visitor_team_id].append("L" if home_won else "W")

    conferences = {"East": [], "West": []}
    for team_id, m in meta.items():
        res = results.get(team_id, [])
        wins, losses = res.count("W"), res.count("L")
        conferences[m["conference"]].append({
            "team": m,
            "wins": wins,
            "losses": losses,
            "pct": round(wins / (wins + losses), 3) if res else 0.0,
            "home": _record(home.get(team_id, [])),
            "away": _record(away.get(team_id, [])),
            "last10": _record(res[-10:]),
            "streak": _streak(res),
        })

    for rows in conferences.values():
        rows.sort(key=lambda r: (-r["pct"], -r["wins"], r["losses"], r["team"]["name"]))
        if rows:
            leader = rows[0]
            for i, row in enumerate(rows, start=1):
                row["rank"] = i
                row["games_behind"] = ((leader["wins"] - row["wins"]) + (row["losses"] - leader["losses"])) / 2

    return {"season": current_season(), "east": conferences["East"], "west": conferences["West"]}


def standings(db: Session) -> dict:
    return _cached(f"rankings:standings:{current_season()}", lambda: _compute_standings(db))


# ── Defesa das equipas ───────────────────────────────────────────────────────

def _rank(rows: list[dict], fields) -> None:
    """ranks[campo] = posição (1 = valor mais alto = equipa que mais concede)."""
    for field in fields:
        ordered = sorted(rows, key=lambda r: r[field], reverse=True)
        for i, row in enumerate(ordered, start=1):
            row.setdefault("ranks", {})[field] = i


def _season_logs(db: Session):
    """Gamelogs desta época (jogos em que o jogador jogou), com o jogador."""
    season_start, _ = current_season_dates()
    return (
        db.query(PlayerGameLog, Player)
        .outerjoin(Player, Player.id == PlayerGameLog.player_id)
        .filter(
            PlayerGameLog.game_date >= season_start,
            or_(PlayerGameLog.min.is_(None), PlayerGameLog.min > 0),
        )
        .all()
    )


def _compute_team_defense(db: Session) -> dict:
    meta = _team_meta(db)
    games = _season_games(db)
    game_ids = {g.nba_game_id for g in games if g.nba_game_id}

    allowed, scored, played = defaultdict(int), defaultdict(int), defaultdict(int)
    for g in games:
        allowed[g.home_team_id] += g.visitor_score
        allowed[g.visitor_team_id] += g.home_score
        scored[g.home_team_id] += g.home_score
        scored[g.visitor_team_id] += g.visitor_score
        played[g.home_team_id] += 1
        played[g.visitor_team_id] += 1

    # Ressaltos/assistências/triplos sofridos: soma dos jogadores adversários por jogo
    per_game = defaultdict(lambda: defaultdict(int))      # (abbr, game_id) -> stat -> soma
    for log, _player in _season_logs(db):
        if log.game_id not in game_ids or not log.opponent_team_abbr:
            continue
        bucket = per_game[(log.opponent_team_abbr, log.game_id)]
        for stat in ("reb", "ast", "fg3m"):
            bucket[stat] += getattr(log, stat) or 0
    by_abbr = defaultdict(list)
    for (abbr, _gid), stats in per_game.items():
        by_abbr[abbr].append(stats)

    rows = []
    for team_id, m in meta.items():
        n = played.get(team_id, 0)
        if n == 0:
            continue
        logs = by_abbr.get(m["abbr"], [])
        rows.append({
            "team": m,
            "games": n,
            "opp_pts": round(allowed[team_id] / n, 1),
            "pts": round(scored[team_id] / n, 1),
            "diff": round((scored[team_id] - allowed[team_id]) / n, 1),
            **{f"opp_{s}": round(sum(x[s] for x in logs) / len(logs), 1) if logs else 0.0
               for s in ("reb", "ast", "fg3m")},
        })
    _rank(rows, ("opp_pts", "opp_reb", "opp_ast", "opp_fg3m"))
    rows.sort(key=lambda r: r["ranks"]["opp_pts"])
    return {"season": current_season(), "teams": rows}


def team_defense(db: Session) -> dict:
    return _cached(f"rankings:defense:{current_season()}", lambda: _compute_team_defense(db))


# ── Defesa por posição (DvP) ─────────────────────────────────────────────────

def _player_matches(player: Player | None, position: str) -> bool:
    if player is None:
        return False
    detail = player.position_detail
    nba_group = NBA_GROUP.get((player.position or "").split("-")[0])
    if position in GROUP_POSITIONS:                       # G / F
        return detail in GROUP_POSITIONS[position] if detail else nba_group == position
    if position == "C":                                   # o "Center" da NBA não é ambíguo
        return detail == "C" if detail else nba_group == "C"
    return detail == position                             # PG / SG / SF / PF: só com posição detalhada


def _compute_dvp(db: Session, position: str) -> dict:
    meta = _team_meta(db)
    game_ids = {g.nba_game_id for g in _season_games(db) if g.nba_game_id}

    per_game = defaultdict(lambda: defaultdict(int))
    logs_total = logs_detailed = 0
    for log, player in _season_logs(db):
        if log.game_id not in game_ids or not log.opponent_team_abbr:
            continue
        logs_total += 1
        if player is not None and player.position_detail:
            logs_detailed += 1
        if not _player_matches(player, position):
            continue
        bucket = per_game[(log.opponent_team_abbr, log.game_id)]
        for stat in STATS:
            bucket[stat] += getattr(log, stat) or 0
    by_abbr = defaultdict(list)
    for (abbr, _gid), stats in per_game.items():
        by_abbr[abbr].append(stats)

    rows = []
    for m in meta.values():
        logs = by_abbr.get(m["abbr"], [])
        if not logs:
            continue
        avg = {s: round(sum(x[s] for x in logs) / len(logs), 1) for s in STATS}
        avg["pra"] = round(avg["pts"] + avg["reb"] + avg["ast"], 1)
        rows.append({"team": m, "games": len(logs), **avg})
    _rank(rows, (*STATS, "pra"))
    rows.sort(key=lambda r: r["ranks"]["pts"])
    return {
        "season": current_season(),
        "position": position,
        # parte dos jogos com jogador de posição detalhada conhecida (PG/SG/SF/PF)
        "coverage": round(logs_detailed / logs_total, 3) if logs_total else 0.0,
        "teams": rows,
    }


VALID_POSITIONS = (*DETAILED_POSITIONS, "G", "F")


def defense_vs_position(db: Session, position: str) -> dict:
    position = position.upper()
    if position not in VALID_POSITIONS:
        raise ServiceError(f"Posição inválida. Usa uma de: {', '.join(VALID_POSITIONS)}", 400)
    return _cached(f"rankings:dvp:{current_season()}:{position}", lambda: _compute_dvp(db, position))


def team_rank_vs_position(db: Session, team_abbr: str, position: str) -> dict | None:
    """Linha de uma equipa no DvP (útil para mostrar ao lado de uma prop)."""
    data = defense_vs_position(db, position)
    return next((r for r in data["teams"] if r["team"]["abbr"] == team_abbr), None)



# ── Ranking por posição para uma prop ────────────────────────────────────────

# market_key da prop -> estatísticas do DvP que a compõem
MARKET_TO_DVP = {
    "player_points": ("pts",),
    "player_rebounds": ("reb",),
    "player_assists": ("ast",),
    "player_threes": ("fg3m",),
    "player_blocks": ("blk",),
    "player_steals": ("stl",),
    "player_points_rebounds_assists": ("pts", "reb", "ast"),
    "player_points_assists": ("pts", "ast"),
    "player_points_rebounds": ("pts", "reb"),
    "player_rebounds_assists": ("reb", "ast"),
}


def dvp_position_for(player: Player | None) -> str | None:
    """Posição a usar no DvP: a detalhada (PG..C) se houver; senão o grupo da NBA (G/F/C)."""
    if player is None:
        return None
    if player.position_detail in DETAILED_POSITIONS:
        return player.position_detail
    return NBA_GROUP.get((player.position or "").split("-")[0])


class DvpLookup:
    """Lugar do adversário no ranking por posição, para muitas props de seguida
    (cada posição é carregada uma vez por pedido)."""

    def __init__(self, db: Session):
        self.db = db
        self._by_position: dict[str, dict] = {}
        self._team_meta: dict[int, dict] | None = None

    def _data(self, position: str) -> dict:
        if position not in self._by_position:
            self._by_position[position] = defense_vs_position(self.db, position)
        return self._by_position[position]

    def opponent_factor_inputs(self, player: Player | None, opponent_team_id: int | None,
                               market_key: str) -> tuple[float, float] | None:
        """(o que o adversário concede à posição neste mercado, média da liga), para a projeção."""
        position = dvp_position_for(player)
        components = MARKET_TO_DVP.get(market_key)
        if not position or not components or not opponent_team_id:
            return None
        rows = self._data(position)["teams"]
        values = {row["team"]["id"]: sum(row[c] for c in components) for row in rows}
        if opponent_team_id not in values or not values:
            return None
        return values[opponent_team_id], sum(values.values()) / len(values)

    def for_prop(self, player: Player | None, opponent_team_id: int | None, market_key: str) -> dict | None:
        position = dvp_position_for(player)
        components = MARKET_TO_DVP.get(market_key)
        if not position or not components or not opponent_team_id:
            return None
        rows = self._data(position)["teams"]
        values = {row["team"]["id"]: round(sum(row[c] for c in components), 1) for row in rows}
        if opponent_team_id not in values:
            return None
        ordered = sorted(values.values(), reverse=True)
        value = values[opponent_team_id]
        opp = next(row["team"] for row in rows if row["team"]["id"] == opponent_team_id)
        return {
            "position": position,
            "rank": ordered.index(value) + 1,      # 1 = quem mais concede (empates partilham o lugar)
            "total": len(rows),
            "value": value,
            "opponent_abbr": opp["abbr"],
        }
