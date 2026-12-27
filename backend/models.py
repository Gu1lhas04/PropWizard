from sqlalchemy import JSON, BigInteger, Column, Integer, String, Boolean, DateTime, Float, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func, true as sa_true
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

    # Subscrição
    subscription_tier = Column(String, default="free", nullable=False)  # "free" | "premium"
    stripe_customer_id = Column(String, unique=True, nullable=True)
    stripe_subscription_id = Column(String, unique=True, nullable=True)
    subscription_expires_at = Column(DateTime(timezone=True), nullable=True)

    # Alertas no Telegram: conversa com o bot e que alertas quer receber
    telegram_chat_id = Column(BigInteger, unique=True, nullable=True)
    telegram_alerts = Column(JSON, nullable=True)

    # Nome público (classificação e ligas); sem ele o utilizador não aparece
    username = Column(String(20), unique=True, nullable=True)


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
    position = Column(String, nullable=True)            # NBA: Guard / Forward / Center / Guard-Forward...
    position_detail = Column(String, nullable=True)     # PG / SG / SF / PF / C (dos lineups da Rotowire)

    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    team = relationship("Team", back_populates="players")


class Game(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, index=True)
    nba_game_id = Column(String, unique=True, index=True)
    game_date = Column(DateTime(timezone=True))
    status = Column(String)  # Ex: "7:00 pm ET", "Final"
    
    home_team_id = Column(Integer, ForeignKey("teams.id"), index=True)
    visitor_team_id = Column(Integer, ForeignKey("teams.id"), index=True)
    
    home_score = Column(Integer, nullable=True)
    visitor_score = Column(Integer, nullable=True)

    home_team = relationship("Team", foreign_keys=[home_team_id])
    visitor_team = relationship("Team", foreign_keys=[visitor_team_id])


class PlayerProp(Base):
    __tablename__ = "player_props"

    player_name = Column(String, primary_key=True)  # Chave composta
    market_key = Column(String, primary_key=True)   # Chave composta (ex: 'player_points')

    player_id = Column(Integer, ForeignKey("players.id"), nullable=True)
    line = Column(Float)           # A linha (ex: 25.5)
    over_odds = Column(Float)      # Odd decimal Over (ex: 1.70)
    under_odds = Column(Float)     # Odd decimal Under (ex: 2.10)
    # Casas de apostas (pt-odds-api): over_odds/under_odds são a melhor odd
    # entre as casas nesta linha, e over_book/under_book a casa que a dá.
    over_book = Column(String, nullable=True)
    under_book = Column(String, nullable=True)
    # Comparação: [{"bookmaker", "line", "over_odds", "under_odds"}], uma por casa
    # (a linha da casa mais próxima da principal). Vazio no scraper do covers.com.
    offers = Column(JSON, nullable=True)

    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    player = relationship("Player")


class PlayerGameLog(Base):
    __tablename__ = "player_game_logs"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), index=True)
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
    min = Column(Float, nullable=True)  # Minutes played
    fgm = Column(Integer)  # Added for Field Goals Actual
    fg3m = Column(Integer)
    fg3a = Column(Integer) # Added for 3PM Chances
    fga = Column(Integer)  # Added for Points Chances (Volume)
    
    # Combined stats
    pts_ast = Column(Integer)
    pts_reb = Column(Integer)
    ast_reb = Column(Integer)
    pts_ast_reb = Column(Integer)
    
    # Opponent team
    opponent_team_abbr = Column(String)
    
    player = relationship("Player")


class Wallet(Base):
    __tablename__ = "wallets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    balance = Column(Float, default=1000.0)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User")


class Bet(Base):
    __tablename__ = "bets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    wager_amount = Column(Float)
    total_odds = Column(Float)
    potential_payout = Column(Float)
    status = Column(String, default="PENDING") # PENDING, WON, LOST
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User")
    items = relationship("BetItem", back_populates="bet", cascade="all, delete-orphan")


class BetItem(Base):
    __tablename__ = "bet_items"

    id = Column(Integer, primary_key=True, index=True)
    bet_id = Column(Integer, ForeignKey("bets.id"), index=True)
    player_id = Column(Integer, index=True)
    player_name = Column(String)
    stat_key = Column(String) # pts, ast, etc
    stat_label = Column(String) # Points, Assists
    line = Column(Float)
    selection = Column(String) # OVER, UNDER
    odds = Column(Float)
    game_date = Column(DateTime, nullable=True) # To help grading

    # New fields for opponent context
    opponent_team_id = Column(Integer, nullable=True)
    opponent_team_name = Column(String, nullable=True)
    game_id = Column(String, nullable=True)

    result = Column(String, nullable=True)  # WON, LOST, None (pending)

    bet = relationship("Bet", back_populates="items")




# ── Histórico (para medir quanto as linhas demoram a reagir às lesões) ──────

class PropLineHistory(Base):
    """Uma linha nova sempre que a linha ou as odds de uma prop mudam."""
    __tablename__ = "prop_line_history"

    id = Column(Integer, primary_key=True)
    player_name = Column(String, nullable=False, index=True)
    player_id = Column(Integer, nullable=True, index=True)
    market_key = Column(String, nullable=False)
    line = Column(Float, nullable=True)
    over_odds = Column(Float, nullable=True)
    under_odds = Column(Float, nullable=True)
    captured_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)


class PlayerStatusHistory(Base):
    """Uma linha nova sempre que o estado de um jogador muda num dia de jogo
    (fonte: lineups da Rotowire — ex: questionable -> out)."""
    __tablename__ = "player_status_history"

    id = Column(Integer, primary_key=True)
    player_name = Column(String, nullable=False, index=True)
    player_id = Column(Integer, nullable=True, index=True)
    team = Column(String, nullable=True)
    game_date = Column(String, nullable=False, index=True)   # dia de jogo (ET), YYYY-MM-DD
    status = Column(String, nullable=False)                  # confirmed / probable / questionable / doubtful / out
    play_percentage = Column(Integer, nullable=True)
    is_starter = Column(Boolean, nullable=True)
    source = Column(String, nullable=False, default="rotowire")
    observed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)



class League(Base):
    """Liga privada entre amigos: classificação só com os membros (entra-se com o código)."""
    __tablename__ = "leagues"

    id = Column(Integer, primary_key=True)
    name = Column(String(40), nullable=False)
    code = Column(String(12), unique=True, nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class LeagueMember(Base):
    __tablename__ = "league_members"

    league_id = Column(Integer, ForeignKey("leagues.id", ondelete="CASCADE"), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True, index=True)
    joined_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class PropPick(Base):
    """Uma prop recomendada (taxa de acerto alta na análise) guardada antes do jogo
    e depois corrigida com o game log, para medir se as recomendações acertam."""
    __tablename__ = "prop_picks"
    __table_args__ = (UniqueConstraint("game_id", "player_id", "market_key", name="uq_prop_picks_game_player_market"),)

    id = Column(Integer, primary_key=True)
    game_id = Column(String, nullable=False, index=True)        # NBA game id
    game_time = Column(DateTime(timezone=True), nullable=True, index=True)
    player_id = Column(Integer, nullable=False)
    player_name = Column(String, nullable=False)
    team_name = Column(String, nullable=True)
    opponent = Column(String, nullable=True)
    market_key = Column(String, nullable=False)
    stat_label = Column(String, nullable=False)
    line = Column(Float, nullable=False)
    side = Column(String, nullable=False)                        # OVER / UNDER
    hit_rate = Column(Float, nullable=False)                     # do lado recomendado, últimos 10 jogos
    odds = Column(Float, nullable=True)                          # melhor odd quando foi guardada
    book = Column(String, nullable=True)
    # Porque foi guardada: taxa de acerto >= 80% (hit_pick) e/ou valor esperado >= 3% (ev)
    hit_pick = Column(Boolean, nullable=False, server_default=sa_true(), default=True)
    projection = Column(Float, nullable=True)                    # projeção própria nesse momento
    p_win = Column(Float, nullable=True)                         # probabilidade estimada do lado guardado
    ev = Column(Float, nullable=True)                            # valor esperado do lado guardado (0.05 = +5%)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    result = Column(String, nullable=True)                       # WON / LOST / PUSH / VOID; None = por decidir
    actual = Column(Float, nullable=True)                        # o que o jogador fez
    graded_at = Column(DateTime(timezone=True), nullable=True)
