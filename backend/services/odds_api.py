import logging
import os
import requests
import unicodedata
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import PlayerProp, Player
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv()

API_KEY = os.getenv("THE_ODDS_API_KEY")
BASE_URL = "https://api.the-odds-api.com/v4/sports/basketball_nba/events"

class OddsAPIService:
    def __init__(self, db: Session):
        self.db = db
        self.api_key = os.getenv("THE_ODDS_API_KEY")
        self.base_url = "https://api.the-odds-api.com/v4"

    def fetch_and_cache_player_props(self, sport_event_id: str, team_abbr: str = None):
        """
        Busca props de jogadores para um evento específico e salva no banco.
        sport_event_id: ID do evento retornado pela API (ex: hash MD5)
        team_abbr: Abreviação do time (ex: 'LAL') - opcional, não usado atualmente
        """
        if not self.api_key:
            logger.info("THE_ODDS_API_KEY not found")
            return

        try:
            # Endpoint para props de jogadores
            url = f"{self.base_url}/sports/basketball_nba/events/{sport_event_id}/odds"
            params = {
                "apiKey": self.api_key,
                "regions": "us",
                "markets": "player_points,player_rebounds,player_assists,player_threes,player_blocks,player_steals,player_points_rebounds_assists,player_points_rebounds,player_points_assists,player_rebounds_assists",
                "oddsFormat": "american"
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Limpar props antigos deste jogo para evitar duplicatas/dados velhos
            # Nota: Em produção idealmente faríamos upsert ou soft delete
            self.db.query(PlayerProp).filter(PlayerProp.game_id == sport_event_id).delete()
            
            props_to_add = []
            
            # Mapeamento de nomes de jogadores para IDs (otimização)
            # Carrega todos os jogadores do banco para memória para fazer match rápido
            all_players = self.db.query(Player).all()
            
            def normalize_name(name: str) -> str:
                """Remove sufixos, pontuação e acentos para facilitar o match"""
                # Remove acentos (ex: "Jokić" -> "Jokic", "José" -> "Jose")
                name = ''.join(
                    c for c in unicodedata.normalize('NFD', name)
                    if unicodedata.category(c) != 'Mn'
                )
                
                # Ex: "Jimmy Butler III" -> "jimmy butler"
                # Ex: "Kelly Oubre Jr." -> "kelly oubre"
                name = name.lower().replace(".", "").replace("'", "")
                suffixes = [" jr", " sr", " ii", " iii", " iv"]
                for suffix in suffixes:
                    if name.endswith(suffix):
                        name = name[:-len(suffix)]
                return name.strip()

            # Cria mapa com nomes normalizados
            player_map = {normalize_name(p.name): p.id for p in all_players}

            for bookmaker in data.get("bookmakers", []):
                bm_name = bookmaker["title"]
                for market in bookmaker.get("markets", []):
                    market_key = market["key"]
                    for outcome in market.get("outcomes", []):
                        player_name = outcome["description"]
                        label = outcome.get("name", "Over") # Geralmente é Over/Under, mas a API retorna o nome do jogador no description e o tipo no name
                        
                        # Ajuste: Na API de props, 'description' é o nome do jogador, 'name' é Over/Under
                        # Mas às vezes varia. Vamos assumir padrão:
                        # description: "LeBron James"
                        # name: "Over"
                        
                        # Tenta encontrar o ID do jogador
                        p_id = player_map.get(normalize_name(player_name))
                        
                        prop = PlayerProp(
                            game_id=sport_event_id,
                            player_id=p_id,
                            player_name=player_name,
                            market_key=market_key,
                            description=label, # Over/Under
                            point=outcome.get("point"),
                            price=outcome.get("price"),
                            bookmaker=bm_name
                        )
                        props_to_add.append(prop)
            
            if props_to_add:
                self.db.add_all(props_to_add)
                self.db.commit()
                logger.info(f"Saved {len(props_to_add)} props for game {sport_event_id}")
            
        except Exception as e:
            logger.warning(f"Error fetching odds: {e}")
            self.db.rollback()

    def get_upcoming_nba_events(self):
        """Busca lista de jogos da NBA para pegar os IDs"""
        url = f"https://api.the-odds-api.com/v4/sports/basketball_nba/events"
        params = {
            "apiKey": API_KEY,
            "regions": "us",
            "oddsFormat": "american",
        }
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.warning(f"Error fetching events: {e}")
            return []


def run_props_refresh_job():
    """Scheduler job: atualiza as props de todos os jogos da NBA agendados.
    Corre de 30 em 30 minutos.
    """
    from database import SessionLocal

    db: Session = SessionLocal()
    try:
        service = OddsAPIService(db)
        events = service.get_upcoming_nba_events()
        if not events:
            logger.info("Props refresh: sem eventos NBA disponíveis.")
            return

        logger.info("Props refresh: %d evento(s) encontrado(s).", len(events))
        updated = 0
        for event in events:
            try:
                service.fetch_and_cache_player_props(event["id"])
                updated += 1
            except Exception:
                logger.warning("Props refresh: falha no evento %s", event.get("id"))

        logger.info("Props refresh concluído: %d/%d eventos atualizados.", updated, len(events))
    except Exception:
        logger.exception("Erro no job de atualização de props.")
    finally:
        db.close()
