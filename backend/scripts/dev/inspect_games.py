from datetime import datetime

from database import SessionLocal
from models import Game

db = SessionLocal()
games = db.query(Game).order_by(Game.game_date.asc()).all()

print(f"Total games: {len(games)}")
print(f"Current time: {datetime.now()}")

for game in games:
    print(f"ID: {game.id}, Date: {game.game_date}, Teams: {game.visitor_team_id} @ {game.home_team_id}, Status: {game.status}")

db.close()
