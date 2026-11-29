from nba_api.stats.endpoints import leaguedashptstats
import pandas as pd

# LeBron James ID (just for filtering if needed, but leaguedash returns all, we filter by player_id locally)
PLAYER_ID = 2544
SEASON = "2024-25"

def check_pt_stats(measure_type):
    print(f"\n--- Checking PtMeasureType: {measure_type} ---")
    try:
        # Note: leaguedashptstats returns stats for ALL players. We will fetch and filter for LeBron.
        dash = leaguedashptstats.LeagueDashPtStats(
            pt_measure_type=measure_type,
            season=SEASON,
            season_type_all_star='Regular Season',
            player_or_team='Player'
        )
        dfs = dash.get_data_frames()
        if not dfs:
            print("No data frames returned.")
            return

        df = dfs[0]
        # Filter for LeBron
        player_stats = df[df['PLAYER_ID'] == PLAYER_ID]
        
        if player_stats.empty:
            print(f"Player {PLAYER_ID} not found in result.")
            print("First 5 columns:", df.columns.tolist()[:5])
            print("First 5 rows:", df.head())
        else:
            print("Columns found:", df.columns.tolist())
            print("Player Stats:\n", player_stats.T)

    except Exception as e:
        print(f"Error: {e}")

# Check Passing (Potential Assists)
check_pt_stats('Passing')

# Check Rebounding (Rebound Chances)
check_pt_stats('Rebounding')

# Check CatchAndShoot (3PM chances?)
check_pt_stats('CatchShoot')
