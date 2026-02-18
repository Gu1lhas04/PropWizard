from sqlalchemy.orm import Session
from models import PlayerGameLog, Player
from nba_api.stats.endpoints import playergamelog
from datetime import datetime, timedelta
import time

class NBAStatsService:
    def __init__(self, db: Session):
        self.db = db

    def update_player_gamelog(self, player_id: int):
        """
        Busca os últimos jogos do jogador na NBA API e salva no banco.
        Verifica se precisa atualizar (cache de 24h).
        """
        # Verifica se já temos logs recentes (do último dia)
        last_log = self.db.query(PlayerGameLog).filter(
            PlayerGameLog.player_id == player_id
        ).order_by(PlayerGameLog.game_date.desc()).first()

        # Se temos logs e o último jogo foi há menos de 24h (ou a verificação foi recente),
        # podemos pular. Mas como não temos campo 'last_checked', vamos simplificar:
        # Se temos logs, verificamos se o último jogo salvo é recente.
        # Se o último jogo salvo for de hoje ou ontem, assumimos que está atualizado.
        # (Lógica simplificada para evitar chamadas excessivas)
        
        # Melhor abordagem: Verificar se já fizemos essa busca hoje.
        # Como não temos tabela de controle de update, vamos confiar na data do jogo.
        # Se o último jogo salvo foi há mais de 3 dias, com certeza precisa atualizar.
        # Se foi recente, talvez precise se teve jogo ontem.
        
        # Vamos forçar update se não tiver logs ou se o usuário pedir (via controller).
        # Por enquanto, vamos buscar sempre que chamado, mas o controller vai controlar a frequência.
        
        try:
            # Busca logs da temporada atual (2025-26)
            season = "2025-26" 
            
            # Delay para não estourar rate limit da NBA API
            time.sleep(0.6) 
            
            gamelog = playergamelog.PlayerGameLog(player_id=player_id, season=season)
            data_frames = gamelog.get_data_frames()
            
            if not data_frames or data_frames[0].empty:
                print(f"No logs found for player {player_id} in season {season}")
                return

            df = data_frames[0]
            
            for index, row in df.iterrows():
                game_id = row['Game_ID']
                
                # Verifica se esse jogo já está salvo
                exists = self.db.query(PlayerGameLog).filter(
                    PlayerGameLog.player_id == player_id,
                    PlayerGameLog.game_id == game_id
                ).first()

                if not exists:
                    # Converter data "NOV 20, 2024" para datetime
                    game_date_str = row['GAME_DATE']
                    game_date = datetime.strptime(game_date_str, '%b %d, %Y')
                    
                    # Extract opponent from matchup (e.g., "LAL @ GSW" or "GSW vs. LAL")
                    matchup = row['MATCHUP']
                    opponent_abbr = None
                    if ' @ ' in matchup:
                        # Away game: "LAL @ GSW" -> opponent is GSW
                        opponent_abbr = matchup.split(' @ ')[1].strip()
                    elif ' vs. ' in matchup:
                        # Home game: "GSW vs. LAL" -> opponent is LAL
                        opponent_abbr = matchup.split(' vs. ')[1].strip()
                    
                    # Parse minutes "36:20" -> 36.33
                    min_val = None
                    try:
                        raw_min = row['MIN']
                        if isinstance(raw_min, str) and ':' in raw_min:
                            parts = raw_min.split(':')
                            min_val = round(int(parts[0]) + int(parts[1]) / 60, 1)
                        else:
                            min_val = round(float(raw_min), 1)
                    except Exception:
                        pass

                    # Calculate combined stats
                    pts = row['PTS']
                    ast = row['AST']
                    reb = row['REB']

                    log = PlayerGameLog(
                        player_id=player_id,
                        game_id=game_id,
                        game_date=game_date,
                        matchup=matchup,
                        wl=row['WL'],
                        min=min_val,
                        pts=pts,
                        ast=ast,
                        reb=reb,
                        stl=row['STL'],
                        blk=row['BLK'],
                        tov=row['TOV'],
                        fgm=row['FGM'],   # Added
                        fg3m=row['FG3M'],
                        fg3a=row['FG3A'], # Added
                        fga=row['FGA'],   # Added
                        
                        pts_ast=pts + ast,
                        pts_reb=pts + reb,
                        ast_reb=ast + reb,
                        pts_ast_reb=pts + ast + reb,
                        opponent_team_abbr=opponent_abbr
                    )
                    self.db.add(log)
            
            self.db.commit()
            print(f"Updated gamelogs for player {player_id}")

        except Exception as e:
            print(f"Error updating gamelog: {e}")
            self.db.rollback()

    def get_player_history(self, player_id: int, limit: int = 10, opponent: str = None, without_teammate_ids: list[int] = None):
        # Deduplicate by game_id — keep the first inserted (lowest id)
        from sqlalchemy import func as sa_func
        subq = (
            self.db.query(sa_func.min(PlayerGameLog.id).label("min_id"))
            .filter(PlayerGameLog.player_id == player_id)
            .group_by(PlayerGameLog.game_id)
            .subquery()
        )
        query = (
            self.db.query(PlayerGameLog)
            .filter(PlayerGameLog.id == subq.c.min_id)
        )

        if without_teammate_ids:
            # Find games where ANY of the teammates PLAYED
            teammate_games_subq = (
                self.db.query(PlayerGameLog.game_id)
                .filter(PlayerGameLog.player_id.in_(without_teammate_ids))
                .subquery()
            )
            # Exclude those games from our player's history
            query = query.filter(PlayerGameLog.game_id.notin_(teammate_games_subq))

        if opponent:
            query = query.filter(PlayerGameLog.opponent_team_abbr == opponent)
            
        return (
            query.order_by(PlayerGameLog.game_date.desc())
            .limit(limit)
            .all()
        )
