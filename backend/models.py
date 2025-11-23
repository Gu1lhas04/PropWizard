from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship, declarative_base
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=True)  # nullable para users que usam Google OAuth
    google_id = Column(String, unique=True, nullable=True)  # para autenticação Google
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    image = Column(String, nullable=True)
    conference = Column(String, nullable=True)      # Ex: East, West
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    conf_rank = Column(Integer, default=0)

    # Relação com jogadores
    players = relationship("Player", back_populates="team")


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    image = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    position = Column(String, nullable=True)

    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    team = relationship("Team", back_populates="players")


class Game(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, index=True)
    nba_game_id = Column(String, unique=True, index=True)
    game_date = Column(DateTime(timezone=True))
    status = Column(String)  # Ex: "7:00 pm ET", "Final"
    
    home_team_id = Column(Integer, ForeignKey("teams.id"))
    visitor_team_id = Column(Integer, ForeignKey("teams.id"))
    
    home_score = Column(Integer, nullable=True)
    visitor_score = Column(Integer, nullable=True)

    home_team = relationship("Team", foreign_keys=[home_team_id])
    visitor_team = relationship("Team", foreign_keys=[visitor_team_id])


class PlayerProp(Base):
    __tablename__ = "player_props"

    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(String, index=True)  # ID do jogo na The Odds API (ou nosso ID interno se mapearmos)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=True)  # Link opcional com nosso player
    player_name = Column(String, index=True)  # Nome retornado pela API (para fallback)
    
    market_key = Column(String)  # ex: 'player_points', 'player_assists'
    description = Column(String)  # ex: 'Over', 'Under'
    point = Column(Float)  # A linha (ex: 25.5)
    price = Column(Integer)  # A odd (ex: -110)
    bookmaker = Column(String)  # ex: 'DraftKings'
    
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    player = relationship("Player")


class PlayerGameLog(Base):
    __tablename__ = "player_game_logs"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"))
    game_id = Column(String, index=True) # NBA Game ID
    game_date = Column(DateTime)
    matchup = Column(String) # ex: "LAL @ GSW"
    wl = Column(String) # "W" or "L"
    
    pts = Column(Integer)
    ast = Column(Integer)
    reb = Column(Integer)
    stl = Column(Integer)
    blk = Column(Integer)
    tov = Column(Integer)
    fg3m = Column(Integer)
    
    # Combined stats
    pts_ast = Column(Integer)
    pts_reb = Column(Integer)
    ast_reb = Column(Integer)
    pts_ast_reb = Column(Integer)
    
    # Opponent team
    opponent_team_abbr = Column(String)
    
    player = relationship("Player")