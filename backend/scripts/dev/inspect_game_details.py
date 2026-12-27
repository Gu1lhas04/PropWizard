import os
import sys

from dotenv import load_dotenv

# Add backend directory to path
sys.path.append(os.path.join(os.getcwd(), "backend"))

load_dotenv(dotenv_path="backend/.env")
load_dotenv(dotenv_path=".env")

import json

from nba_api.live.nba.endpoints import boxscore

GAME_ID = "0022500048" # Pacers vs Cavs

print(f"Fetching boxscore for Game ID: {GAME_ID}")

try:
    box = boxscore.BoxScore(game_id=GAME_ID)
    data = box.get_dict()
    print("Success!")
    print(json.dumps(data, indent=2))
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
