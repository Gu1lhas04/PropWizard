import datetime
from fastapi import APIRouter
from nba_api.stats.endpoints import scoreboardv2
from models import Game
from database import SessionLocal

router = APIRouter()

@router.get("/live-scoreboard")
def get_live_scoreboard():
    """Return live games from NBA scoreboard endpoint for today (ET time)."""
    # NBA games are organized by ET date. 
    # If it's 01:00 AM UTC on Nov 22, it's 20:00 PM ET on Nov 21.
    # We want the games for the current "NBA day".
    # A simple heuristic is to subtract 6 hours from UTC to get the "NBA date" roughly.
    # (ET is UTC-5, but games can go late, so -6 covers up to 6 AM UTC which is 1 AM ET)
    utc_now = datetime.datetime.now(datetime.timezone.utc)
    et_now = utc_now - datetime.timedelta(hours=5) 
    # If it's early morning in ET (e.g. 00:00 to 04:00), we might still want the "previous" day if we consider "night games".
    # But usually ScoreboardV2 for a specific date covers that day's games.
    # If it is 1 AM ET on Nov 22, the games listed for Nov 22 start in the evening of Nov 22.
    # The games currently playing (started Nov 21 PM) are under Nov 21.
    # So if it is currently 1 AM ET (Nov 22), we actually want Nov 21 scoreboard if we want to see active games.
    # Let's say the "switch" happens at 6 AM ET (11 AM UTC). Before that, show yesterday's games (which might be live).
    # After that, show today's games.
    
    # Adjust logic: if hour < 11 (UTC), use yesterday. Else use today.
    # 11 AM UTC = 6 AM ET.
    
    if utc_now.hour < 11:
        target_date = utc_now - datetime.timedelta(days=1)
    else:
        target_date = utc_now
        
    today_str = target_date.strftime("%Y-%m-%d")
    
    board = scoreboardv2.ScoreboardV2(game_date=today_str)
    # board.game_header.get_dict()['data'] returns a list of rows; each row is a list of fields.
    # We'll map the relevant fields to a dict compatible with our Game model.
    # Fields (based on nba_api docs):
    # 0: GAME_DATE_EST, 1: GAME_ID, 2: GAME_STATUS_TEXT, 3: GAME_STATUS, 4: GAMECODE, 5: HOME_TEAM_ID, 6: VISITOR_TEAM_ID, ...
    # For simplicity we extract a subset we need.
    # Get header data
    header_data = board.game_header.get_dict()
    raw_games = header_data.get('data', [])
    
    # Get line score data for actual scores
    line_score_data = board.line_score.get_dict()
    line_score_rows = line_score_data.get('data', [])
    # Map: (GAME_ID, TEAM_ID) -> PTS
    # Headers: GAME_DATE_EST, GAME_SEQUENCE, GAME_ID, TEAM_ID, ..., PTS (index 22 usually)
    # Let's find the index of 'PTS', 'GAME_ID', 'TEAM_ID' dynamically to be safe
    headers = line_score_data.get('headers', [])
    try:
        idx_game_id = headers.index('GAME_ID')
        idx_team_id = headers.index('TEAM_ID')
        idx_pts = headers.index('PTS')
    except ValueError:
        # Fallback indices if headers missing (unlikely)
        idx_game_id = 2
        idx_team_id = 3
        idx_pts = 22

    scores_map = {}
    for row in line_score_rows:
        g_id = row[idx_game_id]
        t_id = row[idx_team_id]
        pts = row[idx_pts]
        scores_map[(g_id, t_id)] = pts

    # Fetch all teams to map IDs to names/images
    db = SessionLocal()
    from models import Team
    teams = db.query(Team).all()
    
    from nba_api.stats.static import teams as nba_teams
    nba_teams_list = nba_teams.get_teams()
    nba_teams_map = {t['id']: t for t in nba_teams_list}
    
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
        # g[3] is GAME_STATUS_ID: 1=Scheduled, 2=In Progress, 3=Final
        game_status_id = g[3]
        status_text = g[4]
        
        # Get scores from our map
        home_score = scores_map.get((game_id, home_id_nba))
        visitor_score = scores_map.get((game_id, visitor_id_nba))
        
        # If scheduled (1), ensure scores are None
        if game_status_id == 1:
            home_score = None
            visitor_score = None
            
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
    
    db.close()
    return {"games": result}
