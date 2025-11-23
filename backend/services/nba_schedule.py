from sqlalchemy.orm import Session
from models import Game, Team
from nba_api.stats.endpoints import scoreboardv2
from nba_api.stats.static import teams as nba_teams
from datetime import datetime, timedelta
import time

class NBAScheduleService:
    def __init__(self, db: Session):
        self.db = db
        self.nba_teams_map = {t['id']: t for t in nba_teams.get_teams()}

    def _get_team_by_nba_id(self, nba_id: int):
        """Finds a team in the DB by NBA ID, or fuzzy match by name."""
        info = self.nba_teams_map.get(nba_id)
        if not info:
            return None

        full = info["full_name"]
        nick = info["nickname"]

        # Try finding by exact name match (or partial)
        t = self.db.query(Team).filter(Team.name.ilike(f"%{full}%")).first()
        if t: return t
        
        t = self.db.query(Team).filter(Team.name.ilike(f"%{nick}%")).first()
        if t: return t

        return None

    def update_upcoming_games(self, days: int = 7):
        """
        Fetches games for the next 'days' days from NBA API and saves to DB.
        """
        today = datetime.now()
        
        print(f"Updating schedule for next {days} days starting {today.strftime('%Y-%m-%d')}")

        for i in range(days):
            date_obj = today + timedelta(days=i)
            date_str = date_obj.strftime('%Y-%m-%d')
            
            try:
                # Fetch scoreboard for the date
                board = scoreboardv2.ScoreboardV2(game_date=date_str)
                games_data = board.game_header.get_dict()['data']
                
                if not games_data:
                    print(f"No games found for {date_str}")
                    continue

                for g in games_data:
                    nba_game_id = g[2] # GAME_ID
                    status_text = g[4] # GAME_STATUS_TEXT
                    home_id_nba = g[6] # HOME_TEAM_ID
                    visitor_id_nba = g[7] # VISITOR_TEAM_ID
                    
                    # Check if game exists
                    game = self.db.query(Game).filter(Game.nba_game_id == nba_game_id).first()
                    
                    if not game:
                        # Map teams
                        home = self._get_team_by_nba_id(home_id_nba)
                        visitor = self._get_team_by_nba_id(visitor_id_nba)
                        
                        if home and visitor:
                            # Parse date
                            try:
                                game_date = datetime.strptime(g[0], "%Y-%m-%dT%H:%M:%S")
                            except:
                                game_date = date_obj

                            game = Game(
                                nba_game_id=nba_game_id,
                                game_date=game_date,
                                status=status_text,
                                home_team_id=home.id,
                                visitor_team_id=visitor.id,
                                home_score=0, # Default
                                visitor_score=0 # Default
                            )
                            self.db.add(game)
                            print(f"Saved game: {visitor.name} @ {home.name} on {date_str}")
                    else:
                        # Update status if needed
                        if game.status != status_text:
                            game.status = status_text
                            
                self.db.commit()
                time.sleep(0.6) # Rate limit

            except Exception as e:
                print(f"Error fetching schedule for {date_str}: {e}")
                self.db.rollback()
