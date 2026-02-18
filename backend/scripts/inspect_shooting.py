from nba_api.stats.endpoints import leaguedashptstats, playerdashptshots
import pandas as pd

PLAYER_ID = 2544 # LeBron
SEASON = "2024-25"

def check_pt_stats(measure_type):
    print(f"\n--- Checking PtMeasureType: {measure_type} ---")
    try:
        dash = leaguedashptstats.LeagueDashPtStats(
            pt_measure_type=measure_type,
            season=SEASON,
            season_type_all_star='Regular Season',
            player_or_team='Player'
        )
        df = dash.get_data_frames()[0]
        player_stats = df[df['PLAYER_ID'] == PLAYER_ID]
        if not player_stats.empty:
            print(player_stats.T)
        else:
            print("Player not found.")
    except Exception as e:
        print(f"Error: {e}")

# Check Drives (for Points possibilities)
check_pt_stats('Drives')

# Check Efficiency (maybe has something?)
check_pt_stats('Efficiency')

print("\n--- Checking General Shooting (Close Def > 6ft - Wide Open) ---")
try:
    # This specific endpoint is tricky, often requires specific params for "General" or specific dashboards
    # 'ShotDashboardGeneral' is often just basic splits. 
    # Let's try to find "Close Defender" dashboard if accessible via an endpoint.
    # Actually, playerdashptshots returns multiple dataframes. 
    # 0: Overall, 1: General, 2: Shot Clock, 3: Dribbles, 4: Touch Time, 5: Close Def, 6: Closest Def > 10ft?
    
    # We'll fetch all and see names/columns
    dash = playerdashptshots.PlayerDashPtShots(
        team_id=0,
        player_id=PLAYER_ID,
        season=SEASON,
        season_type_all_star='Regular Season'
    )
    dfs = dash.get_data_frames()
    for i, df in enumerate(dfs):
        print(f"\nDataFrame {i} Columns: {df.columns.tolist()[:10]}...")
        if 'FG3A' in df.columns:
            print(df[['FG3M', 'FG3A', 'FG3_PCT']].head(1))
            
except Exception as e:
    print(f"Error fetching shots: {e}")
