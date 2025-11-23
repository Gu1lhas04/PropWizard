from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Player, PlayerProp, Team
from services.odds_api import OddsAPIService
from datetime import datetime, timedelta
import pytz

router = APIRouter(prefix="/props", tags=["props"])

def match_team_name(db_name: str, api_name: str) -> bool:
    """Helper simples para comparar nomes de times"""
    # Ex: "Los Angeles Lakers" vs "L.A. Lakers" ou "Lakers"
    # Por enquanto vamos assumir que a API retorna nomes completos ou muito parecidos
    return db_name.lower() in api_name.lower() or api_name.lower() in db_name.lower()

@router.get("/player/{player_id}")
def get_player_props(player_id: int, force_refresh: bool = False, db: Session = Depends(get_db)):
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    if not player.team:
        return {"message": "Player has no team", "props": []}

    # Lógica de Cache:
    # Se force_refresh=True -> Ignora cache e busca novo
    # Se force_refresh=False -> Usa cache se existir (independente da idade)
    
    cache_valid = False
    
    if not force_refresh:
        # Verifica se existe ALGUM prop para qualquer jogador deste time
        # Se existir, assumimos que temos dados "válidos" (o usuário decide quando atualizar)
        existing_team_props = db.query(PlayerProp).join(Player).filter(
            Player.team_id == player.team_id
        ).first()

        if existing_team_props:
            cache_valid = True
            print(f"Cache hit for team {player.team.name} (User controlled refresh)")

    if not cache_valid:
        # Cache inválido ou inexistente. Precisamos buscar na API.
        service = OddsAPIService(db)
        
        # 2. Buscar eventos na API para encontrar o jogo do time do jogador
        events = service.get_upcoming_nba_events()
        
        target_event_id = None
        for event in events:
            home_team = event["home_team"]
            away_team = event["away_team"]
            
            # Verifica se o time do jogador está neste jogo
            if match_team_name(player.team.name, home_team) or match_team_name(player.team.name, away_team):
                target_event_id = event["id"]
                break
        
        if target_event_id:
            # 3. Se achou o jogo, busca e cacheia TODAS as props desse jogo
            # Isso vai salvar props para o jogador atual e todos os outros do jogo
            print(f"Fetching fresh props for game {target_event_id} (Team: {player.team.name})")
            service.fetch_and_cache_player_props(sport_event_id=target_event_id)
        else:
            print(f"No upcoming game found in Odds API for team {player.team.name}")

    # 4. Retorna props do banco (seja do cache antigo ou do novo fetch)
    props = db.query(PlayerProp).filter(PlayerProp.player_id == player_id).all()
    
    # Agrupar por mercado para facilitar no frontend
    grouped_props = {}
    for prop in props:
        if prop.market_key not in grouped_props:
            grouped_props[prop.market_key] = []
        
        grouped_props[prop.market_key].append({
            "bookmaker": prop.bookmaker,
            "label": prop.description, # Over/Under
            "point": prop.point,
            "price": prop.price,
            "last_updated": prop.last_updated
        })

    return {
        "player_name": player.name,
        "team": player.team.name,
        "props": grouped_props
    }
