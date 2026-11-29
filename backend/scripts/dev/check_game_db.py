import sys
import os
from dotenv import load_dotenv

# Add backend directory to path
sys.path.append(os.path.join(os.getcwd(), "backend"))

load_dotenv(dotenv_path="backend/.env")
load_dotenv(dotenv_path=".env")

from database import SessionLocal
from models import Game

db = SessionLocal()
game_id = 22500048
game = db.query(Game).filter(Game.id == game_id).first()

if game:
    print(f"Game found: {game.id} - {game.nba_game_id}")
else:
    print("Game NOT found in DB")
    
db.close()
