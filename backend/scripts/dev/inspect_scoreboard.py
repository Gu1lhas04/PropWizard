import datetime
import sys
import os

# Add current directory to path to find models/database
sys.path.append(os.getcwd())
sys.path.append(os.path.join(os.getcwd(), "backend"))

from dotenv import load_dotenv
load_dotenv(dotenv_path="backend/.env")
load_dotenv(dotenv_path=".env")

from nba_api.stats.endpoints import scoreboardv2
from nba_api.stats.static import teams as nba_teams
from backend.database import SessionLocal
from backend.models import Team

try:
    utc_now = datetime.datetime.now(datetime.timezone.utc)
    if utc_now.hour < 11:
        target_date = utc_now - datetime.timedelta(days=1)
    else:
        target_date = utc_now
        
    today_str = target_date.strftime("%Y-%m-%d")
    print(f"Fetching for date: {today_str}")
    
    board = scoreboardv2.ScoreboardV2(game_date=today_str)
    
    # Get header data
    header_data = board.game_header.get_dict()
    raw_games = header_data.get('data', [])
    
    # Get line score data for actual scores
    line_score_data = board.line_score.get_dict()
    line_score_rows = line_score_data.get('data', [])
    headers = line_score_data.get('headers', [])
    try:
        idx_game_id = headers.index('GAME_ID')
        idx_team_id = headers.index('TEAM_ID')
        idx_pts = headers.index('PTS')
    except ValueError:
        idx_game_id = 2
        idx_team_id = 3
        idx_pts = 22

    scores_map = {}
    for row in line_score_rows:
        g_id = row[idx_game_id]
        t_id = row[idx_team_id]
        pts = row[idx_pts]
        scores_map[(g_id, t_id)] = pts
        
    print(f"Scores Map Size: {len(scores_map)}")

    nba_teams_list = nba_teams.get_teams()
    nba_teams_map = {t['id']: t for t in nba_teams_list}
    
    db = SessionLocal()
    teams = db.query(Team).all()
    print(f"Loaded {len(teams)} teams from DB")
    
    result = []
    for g in raw_games:
        game_id = g[2]
        home_id_nba = g[6]
        visitor_id_nba = g[7]
        
        home_nba_info = nba_teams_map.get(home_id_nba)
        visitor_nba_info = nba_teams_map.get(visitor_id_nba)
        
        home_name = home_nba_info['full_name'] if home_nba_info else "Unknown"
        visitor_name = visitor_nba_info['full_name'] if visitor_nba_info else "Unknown"
        
        # Find in DB to get logo (image)
        home_team_db = next((t for t in teams if t.name == home_name or t.name in home_name), None)
        visitor_team_db = next((t for t in teams if t.name == visitor_name or t.name in visitor_name), None)
        
        # Parse status
        game_status_id = g[3]
        status_text = g[4]
        
        # Get scores from our map
        home_score = scores_map.get((game_id, home_id_nba))
        visitor_score = scores_map.get((game_id, visitor_id_nba))
        
        # If scheduled (1), ensure scores are None
        if game_status_id == 1:
            home_score = None
            visitor_score = None
            
        print(f"Game {game_id}: {status_text} (Status ID: {game_status_id})")
        print(f"  Scores: {home_score} - {visitor_score}")
        
        game_dict = {
            "id": int(game_id),
            "nba_game_id": game_id,
            "game_date": g[0],
            "status": status_text,
            "home_team": home_name,
            "home_team_id": home_team_db.id if home_team_db else 0,
            "home_team_image": home_team_db.image if home_team_db else None,
            "home_score": home_score,
            "visitor_team": visitor_name,
            "visitor_team_id": visitor_team_db.id if visitor_team_db else 0,
            "visitor_team_image": visitor_team_db.image if visitor_team_db else None,
            "visitor_score": visitor_score,
        }
        result.append(game_dict)
        
    print("Success! Processed all games.")
    db.close()

except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
