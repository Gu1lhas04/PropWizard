from nba_api.stats.endpoints import playerdashptshots
import pandas as pd

PLAYER_ID = 2544 # LeBron
SEASON = "2024-25"

print("Fetching Shooting Dashboard...")
try:
    dash = playerdashptshots.PlayerDashPtShots(
        team_id=0,
        player_id=PLAYER_ID,
        season=SEASON,
        season_type_all_star='Regular Season'
    )
    dfs = dash.get_data_frames()
    
    # Check general (0)
    print("\n--- General (Overview) ---")
    if len(dfs) > 0:
        print(dfs[0][['FG3M', 'FG3A', 'FG3_PCT']])
        
    # Check Closest Defender (usually index 4, but let's check names)
    # The API returns them in a specific order. 
    # 0: Overall, 1: General (Location?), 2: Shot Clock, 3: Dribbles, 4: Closest Defender, 5: Closest Def > 10ft, 6: Touch Time
    
    if len(dfs) > 4:
        df_def = dfs[4]
        print("\n--- Closest Defender Breakdown (Index 4) ---")
        print("Columns:", df_def.columns.tolist())
        # Look for range column
        if 'CLOSE_DEF_DIST_RANGE' in df_def.columns:
            print(df_def[['CLOSE_DEF_DIST_RANGE', 'FG3M', 'FG3A', 'FG3_PCT']])
        
    if len(dfs) > 6:
        df_touch = dfs[6]
        print("\n--- Touch Time Breakdown (Index 6) ---")
        if 'TOUCH_TIME_RANGE' in df_touch.columns:
            print(df_touch[['TOUCH_TIME_RANGE', 'FG3M', 'FG3A', 'FG3_PCT']])

except Exception as e:
    print(f"Error: {e}")
