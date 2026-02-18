from nba_api.stats.endpoints import playergamelog
import pandas as pd

PLAYER_ID = 2544 # LeBron
SEASON = "2024-25"

print(f"Fetching logs for Player {PLAYER_ID} Season {SEASON}...")
try:
    gamelog = playergamelog.PlayerGameLog(player_id=PLAYER_ID, season=SEASON)
    dfs = gamelog.get_data_frames()
    if dfs:
        df = dfs[0]
        print("Columns:", df.columns.tolist())
        if 'FGA' in df.columns and 'FG3A' in df.columns:
            print("FGA and FG3A are present.")
            print(df[['GAME_DATE', 'PTS', 'FGA', 'FG3M', 'FG3A']].head())
        else:
            print("MISSING COLUMNS!")
    else:
        print("No data frames returned.")
except Exception as e:
    print(f"Error: {e}")
