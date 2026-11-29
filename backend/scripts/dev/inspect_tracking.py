from nba_api.stats.endpoints import playerdashptpass, playerdashptreb, playerdashptshots
import pandas as pd

# LeBron James ID
PLAYER_ID = 2544
SEASON = "2024-25"

print("Fetching Potential Assists (PlayerDashPtPass)...")
try:
    pass_dash = playerdashptpass.PlayerDashPtPass(
        team_id=0,
        player_id=PLAYER_ID,
        last_n_games=0,
        season=SEASON,
        season_type_all_star='Regular Season'
    )
    df_pass = pass_dash.get_data_frames()[0]
    print("Columns:", df_pass.columns.tolist())
    print(df_pass[['POTENTIAL_AST', 'AST', 'AST_TO_PASS_PCT']].head())
except Exception as e:
    print(f"Error fetching pass dash: {e}")

print("\nFetching Rebound Chances (PlayerDashPtReb)...")
try:
    reb_dash = playerdashptreb.PlayerDashPtReb(
        team_id=0,
        player_id=PLAYER_ID,
        last_n_games=0,
        season=SEASON,
        season_type_all_star='Regular Season'
    )
    df_reb = reb_dash.get_data_frames()[0]
    print("Columns:", df_reb.columns.tolist())
    print(df_reb[['REB', 'REB_CHANCE', 'REB_CHANCE_PCT']].head())
except Exception as e:
    print(f"Error fetching reb dash: {e}")

# For "Triplo" chances (Shots)
print("\nFetching Shot Dashboard (PlayerDashPtShots)...")
try:
    # This endpoint returns 3 dataframes: Overall, General, ShotClock
    # We want General or Closest Defender maybe?
    # Let's check columns first
    shot_dash = playerdashptshots.PlayerDashPtShots(
        team_id=0,
        player_id=PLAYER_ID,
        last_n_games=0,
        season=SEASON,
        season_type_all_star='Regular Season'
    )
    dfs = shot_dash.get_data_frames()
    if dfs:
        df_shot = dfs[0] # Overall
        print("Columns:", df_shot.columns.tolist())
        # Look for potential clues about "chances" or "open shots"
        # Maybe 'FG3A' is the only "chance"? 
        # Or checking general shooting splits
except Exception as e:
    print(f"Error fetching shot dash: {e}")
