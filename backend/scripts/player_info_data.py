# populate_nba_data.py
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker
from nba_api.stats.static import teams, players
from nba_api.stats.endpoints import commonplayerinfo
from datetime import datetime
import time
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv(dotenv_path="../../.env")
load_dotenv(dotenv_path="../.env")
load_dotenv()

from clients.nba_proxy import nba_api_kwargs  # noqa: E402

Base = declarative_base()

# -----------------------------
# Tabelas
# -----------------------------
class Team(Base):
    __tablename__ = "teams"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    image = Column(String, nullable=False)

class Player(Base):
    __tablename__ = "players"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    image = Column(String)
    team_id = Column(Integer)
    age = Column(Integer)
    height_cm = Column(Float)
    weight_kg = Column(Float)
    position = Column(String)

# -----------------------------
# Conexão ao Postgres
# -----------------------------
DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
session = Session()

# -----------------------------
# Criar tabelas
# -----------------------------
Base.metadata.create_all(engine)

# -----------------------------
# Função para buscar info de um jogador com retry
# -----------------------------
def fetch_player_info(player_id, retries=3, pause=2):
    for attempt in range(retries):
        try:
            info = commonplayerinfo.CommonPlayerInfo(player_id=player_id, timeout=30, **nba_api_kwargs()).get_normalized_dict()['CommonPlayerInfo'][0]
            return info
        except Exception as e:
            print(f"Tentativa {attempt+1} falhou para jogador {player_id}: {e}")
            time.sleep(pause)
    return None

# -----------------------------
# Popular equipas
# -----------------------------
nba_teams = teams.get_teams()
for t in nba_teams:
    team = Team(
        id=t['id'],
        name=t['full_name'],
        image=f"https://cdn.nba.com/logos/nba/{t['id']}/global/L/logo.svg"
    )
    session.merge(team)  # merge evita duplicados
session.commit()
print(f"{len(nba_teams)} equipas adicionadas.")

# -----------------------------
# Popular jogadores ativos
# -----------------------------
nba_players = players.get_active_players()
for p in nba_players:
    info = fetch_player_info(p['id'])
    if not info:
        print(f"Falha a obter dados do jogador {p['full_name']}")
        continue

    # Idade
    birthdate = info.get('BIRTHDATE')
    age = None
    if birthdate:
        try:
            birthdate_dt = datetime.strptime(birthdate, "%Y-%m-%dT%H:%M:%S")
            age = int((datetime.today() - birthdate_dt).days / 365.25)
        except Exception:
            age = None

    # Altura (cm)
    height_str = info.get('HEIGHT')
    height_cm = None
    if height_str and "-" in height_str:
        feet, inches = map(int, height_str.split("-"))
        height_cm = round((feet * 12 + inches) * 2.54, 1)

    # Peso (kg)
    weight_lbs = info.get('WEIGHT')
    weight_kg = round(float(weight_lbs) * 0.453592, 1) if weight_lbs else None

    # team_id=0 significa sem equipa (free agent), converter para None
    team_id = info.get('TEAM_ID')
    if team_id == 0:
        team_id = None

    player_obj = Player(
        id=p['id'],
        name=p['full_name'],
        image=f"https://cdn.nba.com/headshots/nba/latest/1040x760/{p['id']}.png",
        team_id=team_id,
        age=age,
        height_cm=height_cm,
        weight_kg=weight_kg,
        position=info.get('POSITION')
    )
    session.merge(player_obj)
    print(f"Adicionado jogador: {p['full_name']}")
    time.sleep(2)  # pausa de 1 segundo entre requests para evitar timeout

session.commit()
print(f"{len(nba_players)} jogadores ativos adicionados.")
