"""
Script para atualizar os resultados (scores) de jogos já terminados.
Usa o cdn.nba.com (sem bloqueios) em vez do stats.nba.com.

Uso:
    python scripts/update_scores.py           # atualiza todos os jogos com scores em falta
    python scripts/update_scores.py --days 7  # só os últimos N dias
"""
import sys
import os
import argparse
import logging
import requests
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(dotenv_path="../.env")
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

from database import SessionLocal
from models import Game

CDN_SCHEDULE_URL = "https://cdn.nba.com/static/json/staticData/scheduleLeagueV2_1.json"


def fetch_nba_schedule() -> dict:
    """Download the full season schedule from NBA CDN. Returns gameId -> score info."""
    logger.info("Downloading NBA schedule from cdn.nba.com...")
    resp = requests.get(CDN_SCHEDULE_URL, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    scores: dict = {}
    for game_date in data.get("leagueSchedule", {}).get("gameDates", []):
        for g in game_date.get("games", []):
            game_id = g.get("gameId")
            if not game_id:
                continue
            home = g.get("homeTeam", {})
            away = g.get("awayTeam", {})
            home_score = home.get("score")
            away_score = away.get("score")
            status = g.get("gameStatusText", "")
            game_status = g.get("gameStatus", 1)  # 1=scheduled, 2=live, 3=final

            scores[game_id] = {
                "home_score": home_score,
                "away_score": away_score,
                "status": status,
                "is_final": game_status == 3,
            }

    logger.info("Schedule loaded: %d games found.", len(scores))
    return scores


def main():
    parser = argparse.ArgumentParser(description="Update NBA game scores from CDN schedule.")
    parser.add_argument("--days", type=int, default=None, help="Only process games from last N days")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        today_midnight = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        # Find games with missing scores
        query = db.query(Game).filter(
            Game.game_date < today_midnight,
            (Game.home_score.is_(None)) | (Game.visitor_score.is_(None)),
        )

        if args.days:
            cutoff = today_midnight - timedelta(days=args.days)
            query = query.filter(Game.game_date >= cutoff)

        games_missing = query.all()

        if not games_missing:
            logger.info("No games with missing scores found.")
            return

        logger.info("%d game(s) with missing scores in DB.", len(games_missing))

        # Fetch the full schedule once
        schedule = fetch_nba_schedule()

        # Update scores
        updated = 0
        not_found = 0

        for game in games_missing:
            gid = game.nba_game_id
            if not gid:
                continue

            # Try exact match and zero-padded match
            info = schedule.get(gid) or schedule.get(gid.zfill(10))

            if not info:
                not_found += 1
                continue

            if not info["is_final"]:
                # Game not finished yet — skip
                continue

            if info["home_score"] is not None:
                game.home_score = info["home_score"]
            if info["away_score"] is not None:
                game.visitor_score = info["away_score"]
            if info["status"]:
                game.status = info["status"]

            updated += 1

        db.commit()
        logger.info("Done. Updated: %d | Not in CDN schedule: %d", updated, not_found)

    except Exception as e:
        logger.error("Error: %s", e)
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
