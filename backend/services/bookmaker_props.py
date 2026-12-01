"""Linhas de props da NBA vindas das casas de apostas (via pt-odds-api).

Substitui o scraper do covers.com. O que faz:

1. Escolhe a linha principal de cada (jogador, mercado). As casas dão várias
   linhas alternativas (ex: Harden assistências 6.5 e 7.5) e há várias casas;
   a principal é a mais equilibrada, ou seja, a de odds over/under mais próximas.
2. Faz o match do nome da casa com o jogador da nossa BD, só entre os
   plantéis das duas equipas do jogo. As casas escrevem os nomes de formas
   diferentes ("Haliburton, Tyrese", "Booker Devin", "Brook Robert Lopez").
3. Compara as casas: na linha principal guarda a melhor odd do over e a
   melhor do under (podem ser de casas diferentes) e, para cada casa, a
   linha dela mais próxima da principal, para mostrar lado a lado.
4. Grava em `player_props` (uma linha por jogador e mercado) e apaga as
   props que já não estão em nenhuma casa (jogos que já aconteceram,
   mercados retirados, por exemplo por lesão).
"""
import logging
import re
import unicodedata
from collections import defaultdict

from sqlalchemy.orm import Session

from models import Player, PlayerProp, Team

logger = logging.getLogger(__name__)

_SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}


def _tokens(name: str) -> list[str]:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    words = re.sub(r"[^a-z\s-]", "", ascii_name.lower().replace(",", " ")).replace("-", " ").split()
    return [w for w in words if w not in _SUFFIXES]


def match_player(name: str, candidates: list[Player]) -> Player | None:
    """O jogador da BD que corresponde ao nome da casa, ou None se não houver
    um único candidato claro (um match errado é pior do que nenhum)."""
    target = _tokens(name)
    if not target:
        return None
    by_tokens = [(p, _tokens(p.name)) for p in candidates]

    rules = (
        lambda t: t == target,                                   # igual
        lambda t: sorted(t) == sorted(target),                   # ordem trocada
        # nome do meio a mais ou a menos ("Brook Robert Lopez" / "Brook Lopez")
        lambda t: len(t) >= 2 and len(target) >= 2
        and (set(t) <= set(target) or set(target) <= set(t))
        and t[-1] in target,
        # mesmo apelido e mesma inicial ("Nic Claxton" / "Nicolas Claxton")
        lambda t: len(t) >= 2 and t[-1] == target[-1] and t[0][0] == target[0][0],
    )
    for rule in rules:
        found = [p for p, t in by_tokens if rule(t)]
        if len(found) == 1:
            return found[0]
        if len(found) > 1:
            return None
    return None


def pick_main_line(options: list[dict]) -> dict:
    """A linha mais equilibrada (odds over/under mais próximas); em empate, a mais baixa."""
    return min(options, key=lambda p: (abs(p["over"] - p["under"]), p["line"]))


BOOKMAKER_NAMES = {"leon": "Leon", "22bet": "22Bet", "lsbet": "LSbet", "betonblack": "BetOnBlack", "bet7": "Bet7"}


def bookmaker_name(key: str) -> str:
    return BOOKMAKER_NAMES.get(key, key)


def compare_bookmakers(options: list[dict], line: float) -> dict:
    """Melhor over e melhor under na linha principal e a oferta de cada casa.

    Só se comparam odds na mesma linha (um over 24.5 a 1.80 não é pior do que
    um over 25.5 a 1.90). A oferta de cada casa é a da linha dela mais
    próxima da principal; em empate, a mais baixa.
    """
    at_line = [o for o in options if float(o["line"]) == line]
    best_over = max(at_line, key=lambda o: o["over"])
    best_under = max(at_line, key=lambda o: o["under"])

    per_book: dict[str, dict] = {}
    for o in options:
        key = (abs(float(o["line"]) - line), float(o["line"]), -o["over"])
        current = per_book.get(o["bookmaker"])
        if current is None or key < current[0]:
            per_book[o["bookmaker"]] = (key, o)
    offers = [
        {"bookmaker": bookmaker_name(o["bookmaker"]), "line": float(o["line"]),
         "over_odds": o["over"], "under_odds": o["under"]}
        for _, o in per_book.values()
    ]
    offers.sort(key=lambda o: (o["line"] != line, o["bookmaker"]))
    return {
        "over_odds": best_over["over"], "over_book": bookmaker_name(best_over["bookmaker"]),
        "under_odds": best_under["under"], "under_book": bookmaker_name(best_under["bookmaker"]),
        "offers": offers,
    }


def _team_rosters(db: Session) -> dict[str, list[Player]]:
    rosters = defaultdict(list)
    teams = {t.id: t.name for t in db.query(Team).all()}
    for player in db.query(Player).filter(Player.team_id.isnot(None)).all():
        rosters[(teams.get(player.team_id) or "").lower()].append(player)
    return rosters


def save_props(db: Session, props: list[dict]) -> dict:
    """Grava as linhas principais em `player_props`. Devolve contagens para o log."""
    props = [p for p in props if p.get("over") and p.get("under") and p.get("line") is not None]
    if not props:
        # Nenhuma prop (casas em baixo ou dia sem jogos): não apagar o que existe.
        return {"saved": 0, "unmatched": 0, "deleted": 0}

    rosters = _team_rosters(db)
    all_players = [p for roster in rosters.values() for p in roster]
    resolved: dict[tuple[str, str, str], Player | None] = {}
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    player_ids: dict[str, int | None] = {}
    unmatched = set()

    # Primeiro o jogador, depois a linha: a mesma pessoa pode vir escrita de
    # forma diferente em cada casa, e as linhas de todas contam para a escolha.
    for prop in props:
        game_key = (prop["home_team"], prop["away_team"], prop["player"])
        if game_key not in resolved:
            candidates = rosters.get(prop["home_team"].lower(), []) + rosters.get(
                prop["away_team"].lower(), []
            )
            resolved[game_key] = match_player(prop["player"], candidates or all_players)
        player = resolved[game_key]
        if player is None:
            unmatched.add(prop["player"])
        player_name = player.name if player else prop["player"]
        player_ids[player_name] = player.id if player else None
        grouped[(player_name, prop["market"])].append(prop)

    rows = {}
    for (player_name, market), options in grouped.items():
        line = float(pick_main_line(options)["line"])
        rows[(player_name, market)] = {
            "player_id": player_ids[player_name],
            "line": line,
            **compare_bookmakers(options, line),
        }

    existing = {(p.player_name, p.market_key): p for p in db.query(PlayerProp).all()}
    for (player_name, market), data in rows.items():
        row = existing.get((player_name, market))
        if row is None:
            db.add(PlayerProp(player_name=player_name, market_key=market, **data))
        else:
            for field, value in data.items():
                setattr(row, field, value)
    stale = [row for key, row in existing.items() if key not in rows]
    for row in stale:
        db.delete(row)
    db.commit()

    if unmatched:
        logger.info("Props sem jogador na BD (%d): %s", len(unmatched), ", ".join(sorted(unmatched)))
    return {"saved": len(rows), "unmatched": len(unmatched), "deleted": len(stale)}


def run_bookmaker_props_job(db: Session) -> dict:
    from cache import cache_delete_pattern
    from clients.pt_odds import fetch_nba_props

    result = save_props(db, fetch_nba_props())
    cache_delete_pattern("analysis:*")
    logger.info(
        "Props das casas: %d guardadas, %d sem jogador, %d apagadas",
        result["saved"], result["unmatched"], result["deleted"],
    )
    return result
