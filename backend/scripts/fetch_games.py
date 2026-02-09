from dotenv import load_dotenv
import os
import sys

# Adicionar o diretório pai ao path para imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv(dotenv_path="../../.env")
load_dotenv(dotenv_path="../.env")
load_dotenv()

from nba_api.stats.endpoints import scoreboardv2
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

MIN_DATE = datetime(2026, 2, 5)  # <==== Começar a gravar APENAS a partir daqui

def get_current_season_dates():
    season_start = datetime(2026, 1, 21)  # customizado por ti
    season_end = datetime(season_start.year + 1, 4, 15)
    return season_start, season_end


def fetch_and_save_games():
    db = SessionLocal()
    init_db()

    nba_teams_list = nba_teams.get_teams()
    nba_teams_map = {t['id']: t for t in nba_teams_list}

    season_start, season_end = get_current_season_dates()

    print(f"\n📅 Fetching ALL regular season games:")
    print(f"   → Season start: {season_start.strftime('%Y-%m-%d')}")
    print(f"   → Season end:   {season_end.strftime('%Y-%m-%d')}\n")

    total_days = (season_end - season_start).days + 1

    for i in range(total_days):
        date_obj = season_start + timedelta(days=i)
        date_str = date_obj.strftime('%Y-%m-%d')

        # 🚫 Ignorar tudo antes de 20-01-2026
        if date_obj < MIN_DATE:
            print(f"Skipping {date_str} (before {MIN_DATE.date()})")
            continue

        print(f"\nFetching {date_str}...")

        try:
            board = scoreboardv2.ScoreboardV2(game_date=date_str)
            games_data = board.game_header.get_dict()['data']

            print(f"  Games found: {len(games_data)}")

            # 🛑 Evita duplicados dentro do mesmo dia
            seen_ids = set()

            for g in games_data:
                nba_game_id = g[2]  # ex: "0022500615"

                if nba_game_id in seen_ids:
                    print(f"  ⚠ Duplicate detected in daily fetch → skipping {nba_game_id}")
                    continue

                seen_ids.add(nba_game_id)

                status_text = g[4]
                home_id_nba = g[6]
                visitor_id_nba = g[7]

                # MAP TEAMS
                def get_team(nba_id):
                    info = nba_teams_map.get(nba_id)
                    if not info:
                        print(f"  NBA team ID not found: {nba_id}")
                        return None

                    full = info["full_name"]
                    nick = info["nickname"]

                    t = db.query(Team).filter(Team.name.ilike(f"%{full}%")).first()
                    if t: return t
                    
                    t = db.query(Team).filter(Team.name.ilike(f"%{nick}%")).first()
                    if t: return t

                    print(f"  Could not map team {full}")
                    return None

                home = get_team(home_id_nba)
                visitor = get_team(visitor_id_nba)
                if not home or not visitor:
                    continue

                # 🛑 Verifica duplicado na base de dados ANTES de guardar
                game = db.query(Game).filter(Game.nba_game_id == nba_game_id).first()

                if not game:
                    game = Game(nba_game_id=nba_game_id)
                    db.add(game)

                # Save game (converter de ET para Lisboa)
                try:
                    dt_naive = datetime.strptime(g[0], "%Y-%m-%dT%H:%M:%S")
                    dt_et = dt_naive.replace(tzinfo=ET)  # Marcar como Eastern Time
                    dt_lisbon = dt_et.astimezone(LISBON)  # Converter para Lisboa
                    game.game_date = dt_lisbon
                except:
                    game.game_date = date_obj.replace(tzinfo=LISBON)

                game.status = status_text
                game.home_team_id = home.id
                game.visitor_team_id = visitor.id

                print(f"  Saved: {visitor.name} @ {home.name}")

            db.commit()

        except Exception as e:
            print(f"ERROR on {date_str}: {e}")
            db.rollback()

        time.sleep(2.5)

    db.close()
    print("\n✅ All games imported from 20 January 2026 onwards!\n")


if __name__ == "__main__":
    fetch_and_save_games()
