from dotenv import load_dotenv
import os
import sys
import re

# Adicionar o diretório pai ao path para imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv(dotenv_path="../../.env")
load_dotenv(dotenv_path="../.env")
load_dotenv()

from nba_api.stats.endpoints import scoreboardv2, boxscoresummaryv2
from nba_api.stats.static import teams as nba_teams
from sqlalchemy.orm import Session
from database import SessionLocal, init_db
from models import Game, Team
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import time

# Fusos horários
ET = ZoneInfo("America/New_York")  # Eastern Time (NBA)
LISBON = ZoneInfo("Europe/Lisbon")  # Lisboa (WET/WEST)

MIN_DATE = datetime(2026, 2, 18)  # <==== Começar a gravar APENAS a partir daqui

def get_current_season_dates():
    season_start = datetime(2025, 10, 20)  # customizado por ti
    season_end = datetime(season_start.year + 1, 4, 15)
    return season_start, season_end


# ── Shared helpers ──

_nba_teams_list = nba_teams.get_teams()
_nba_teams_map = {t['id']: t for t in _nba_teams_list}


def _get_team(db, nba_id):
    """Map an NBA team ID to our DB Team row."""
    info = _nba_teams_map.get(nba_id)
    if not info:
        print(f"  NBA team ID not found: {nba_id}")
        return None

    full = info["full_name"]
    nick = info["nickname"]

    # Try exact match on NBA team ID first (most reliable)
    t = db.query(Team).filter(Team.id == nba_id).first()
    if t: return t

    # Exact name match (case-insensitive)
    t = db.query(Team).filter(Team.name.ilike(full)).first()
    if t: return t
    t = db.query(Team).filter(Team.name.ilike(nick)).first()
    if t: return t

    # Substring fallback (last resort)
    t = db.query(Team).filter(Team.name.ilike(f"%{full}%")).first()
    if t: return t
    t = db.query(Team).filter(Team.name.ilike(f"%{nick}%")).first()
    if t: return t

    print(f"  Could not map team {full}")
    return None


def _save_game(db, g, date_obj):
    """Save/update a single game row from ScoreboardV2 game_header data. Returns the Game or None."""
    nba_game_id = g[2]
    status_text = g[4]
    home_id_nba = g[6]
    visitor_id_nba = g[7]

    home = _get_team(db, home_id_nba)
    visitor = _get_team(db, visitor_id_nba)
    if not home or not visitor:
        return None

    game = db.query(Game).filter(Game.nba_game_id == nba_game_id).first()
    if not game:
        game = Game(nba_game_id=nba_game_id)
        db.add(game)

    # Parse date/time (converter de ET para Lisboa)
    try:
        base_date = datetime.strptime(g[0], "%Y-%m-%dT%H:%M:%S")
        time_match = re.search(r'(\d+):(\d+)\s+(am|pm)\s+ET', status_text, re.IGNORECASE)

        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2))
            period = time_match.group(3).lower()
            if period == 'pm' and hour != 12:
                hour += 12
            elif period == 'am' and hour == 12:
                hour = 0
            dt_et = base_date.replace(hour=hour, minute=minute, tzinfo=ET)
        else:
            dt_et = base_date.replace(tzinfo=ET)

        game.game_date = dt_et.astimezone(LISBON)
    except Exception as e:
        print(f"  Error parsing date/time: {e}")
        game.game_date = date_obj.replace(tzinfo=LISBON)

    game.status = status_text
    game.home_team_id = home.id
    game.visitor_team_id = visitor.id

    print(f"  Saved: {visitor.name} @ {home.name}")
    return game


def _fill_scores_from_board(db, board):
    """Extract LineScore from a ScoreboardV2 response and update DB games.
    Only works for recent dates — ScoreboardV2 returns 0 LineScore rows for old games.
    """
    data = board.get_dict()
    result_sets = data.get("resultSets", [])

    line_score = None
    for rs in result_sets:
        if rs.get("name") == "LineScore":
            line_score = rs
            break

    if not line_score:
        return 0

    ls_headers = line_score["headers"]
    ls_rows = line_score["rowSet"]

    def get_idx(headers, name):
        try:
            return headers.index(name)
        except ValueError:
            return None

    game_id_idx = get_idx(ls_headers, "GAME_ID")
    team_id_idx = get_idx(ls_headers, "TEAM_ID")
    pts_idx = get_idx(ls_headers, "PTS")

    if game_id_idx is None or pts_idx is None:
        return 0

    scores = {}
    for row in ls_rows:
        gid = row[game_id_idx]
        tid = row[team_id_idx] if team_id_idx is not None else None
        pts = row[pts_idx]
        if gid not in scores:
            scores[gid] = []
        scores[gid].append({"team_id": tid, "pts": pts})

    updated = 0
    for gid, team_scores in scores.items():
        db_game = db.query(Game).filter(Game.nba_game_id == gid).first()
        if not db_game or db_game.home_score is not None:
            continue

        if len(team_scores) == 2:
            for ts in team_scores:
                if ts["team_id"] and db_game.home_team_id and ts["team_id"] == db_game.home_team_id:
                    db_game.home_score = ts["pts"]
                elif ts["team_id"] and db_game.visitor_team_id and ts["team_id"] == db_game.visitor_team_id:
                    db_game.visitor_score = ts["pts"]

            # Fallback if team IDs didn't match
            if db_game.home_score is None and db_game.visitor_score is None:
                db_game.visitor_score = team_scores[0]["pts"]
                db_game.home_score = team_scores[1]["pts"]

            updated += 1

    return updated


def _fill_score_for_game(db, db_game):
    """Fetch score for a single game using BoxScoreSummaryV2 (works for any date)."""
    nba_game_id = db_game.nba_game_id
    if not nba_game_id:
        return False

    try:
        box = boxscoresummaryv2.BoxScoreSummaryV2(game_id=nba_game_id)
        data = box.get_dict()
        result_sets = data.get("resultSets", [])

        line_score = None
        for rs in result_sets:
            if rs.get("name") == "LineScore":
                line_score = rs
                break

        if not line_score:
            return False

        headers = line_score["headers"]
        rows = line_score["rowSet"]

        def get_idx(h, name):
            try:
                return h.index(name)
            except ValueError:
                return None

        team_id_idx = get_idx(headers, "TEAM_ID")
        pts_idx = get_idx(headers, "PTS")

        if pts_idx is None or len(rows) < 2:
            return False

        for row in rows:
            tid = row[team_id_idx] if team_id_idx is not None else None
            pts = row[pts_idx]
            if tid and db_game.home_team_id and tid == db_game.home_team_id:
                db_game.home_score = pts
            elif tid and db_game.visitor_team_id and tid == db_game.visitor_team_id:
                db_game.visitor_score = pts

        # Fallback
        if db_game.home_score is None and db_game.visitor_score is None and len(rows) >= 2:
            db_game.visitor_score = rows[0][pts_idx]
            db_game.home_score = rows[1][pts_idx]

        db_game.status = "Final"
        return db_game.home_score is not None

    except Exception as e:
        print(f"    Error fetching boxscore for {nba_game_id}: {e}")
        return False


# ── Main functions ──

def fetch_and_save_games():
    """Fetch games from MIN_DATE onwards (schedule + future games)."""
    db = SessionLocal()
    init_db()

    season_start, season_end = get_current_season_dates()

    print(f"\n📅 Fetching regular season games from {MIN_DATE.date()}:")
    print(f"   → Season end: {season_end.strftime('%Y-%m-%d')}\n")

    total_days = (season_end - season_start).days + 1

    for i in range(total_days):
        date_obj = season_start + timedelta(days=i)
        date_str = date_obj.strftime('%Y-%m-%d')

        if date_obj < MIN_DATE:
            continue

        print(f"\nFetching {date_str}...")

        try:
            board = scoreboardv2.ScoreboardV2(game_date=date_str)
            games_data = board.game_header.get_dict()['data']

            print(f"  Games found: {len(games_data)}")

            seen_ids = set()
            for g in games_data:
                nba_game_id = g[2]
                if nba_game_id in seen_ids:
                    print(f"  ⚠ Duplicate detected → skipping {nba_game_id}")
                    continue
                seen_ids.add(nba_game_id)
                _save_game(db, g, date_obj)

            db.commit()

        except Exception as e:
            print(f"ERROR on {date_str}: {e}")
            db.rollback()

        time.sleep(2.5)

    db.close()
    print(f"\n✅ All games imported from {MIN_DATE.date()} onwards!\n")


def backfill_old_games():
    """Fetch old games from season start up to MIN_DATE (with scores)."""
    db = SessionLocal()
    init_db()

    season_start, _ = get_current_season_dates()
    today = datetime.now()
    end_date = min(MIN_DATE, today)

    total_days = (end_date - season_start).days

    if total_days <= 0:
        print("\n✅ No old games to backfill.\n")
        db.close()
        return

    print(f"\n📅 Backfilling old games: {season_start.date()} → {end_date.date()} ({total_days} days)\n")

    for i in range(total_days):
        date_obj = season_start + timedelta(days=i)
        date_str = date_obj.strftime('%Y-%m-%d')

        # Skip if we already have games with scores for this date
        next_day = date_obj + timedelta(days=1)
        existing = (
            db.query(Game)
            .filter(
                Game.game_date >= date_obj.replace(tzinfo=LISBON),
                Game.game_date < next_day.replace(tzinfo=LISBON),
                Game.home_score.isnot(None),
            )
            .count()
        )
        if existing > 0:
            print(f"  {date_str} — already have {existing} games with scores, skipping")
            continue

        print(f"\n  Fetching {date_str}...")

        try:
            board = scoreboardv2.ScoreboardV2(game_date=date_str)
            games_data = board.game_header.get_dict()['data']

            if not games_data:
                print(f"    No games")
                continue

            print(f"    Games found: {len(games_data)}")

            seen_ids = set()
            for g in games_data:
                nba_game_id = g[2]
                if nba_game_id in seen_ids:
                    continue
                seen_ids.add(nba_game_id)
                _save_game(db, g, date_obj)

            db.flush()

            # Fill scores per game using BoxScoreSummaryV2 (works for any date)
            updated = 0
            for g in games_data:
                nba_gid = g[2]
                db_game = db.query(Game).filter(Game.nba_game_id == nba_gid).first()
                if db_game and db_game.home_score is None:
                    if _fill_score_for_game(db, db_game):
                        updated += 1
                    time.sleep(0.6)
            print(f"    Scores filled: {updated}")

            db.commit()

        except Exception as e:
            print(f"    ERROR on {date_str}: {e}")
            db.rollback()

        time.sleep(2.5)

    db.close()
    print(f"\n✅ Old games backfill complete!\n")


def backfill_scores():
    """Backfill scores for all games missing home_score, using BoxScoreSummaryV2 per game."""
    db = SessionLocal()
    init_db()

    today = datetime.now()

    # Find all past games without scores (not just "Final" — status might still be the scheduled time)
    games_missing = (
        db.query(Game)
        .filter(
            Game.home_score.is_(None),
            Game.game_date < today,
        )
        .order_by(Game.game_date.asc())
        .all()
    )

    if not games_missing:
        print("\n✅ All past games already have scores.\n")
        db.close()
        return

    print(f"\n🔄 Backfilling scores for {len(games_missing)} games...\n")

    updated = 0
    for g in games_missing:
        nba_id = g.nba_game_id
        if not nba_id:
            continue

        print(f"  {g.game_date.date() if g.game_date else '?'} | {nba_id} ...", end=" ")

        if _fill_score_for_game(db, g):
            updated += 1
            print(f"{g.visitor_score} - {g.home_score}")
        else:
            print("no score")

        # Commit every 20 games
        if updated % 20 == 0 and updated > 0:
            db.commit()

        time.sleep(0.6)

    db.commit()
    db.close()
    print(f"\n✅ Score backfill complete! Updated {updated}/{len(games_missing)} games.\n")


if __name__ == "__main__":
    backfill_old_games()    # 1. Buscar jogos antigos (antes de MIN_DATE) com scores
    fetch_and_save_games()  # 2. Buscar jogos de MIN_DATE em diante
    backfill_scores()       # 3. Preencher scores em falta nos jogos Final
