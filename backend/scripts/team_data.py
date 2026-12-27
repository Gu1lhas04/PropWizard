import os
import sys
import time

from dotenv import load_dotenv

# Adiciona a pasta raiz do backend ao sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
load_dotenv(dotenv_path="../../.env")
load_dotenv(dotenv_path="../.env")
load_dotenv()

from nba_api.stats.endpoints import teaminfocommon
from nba_api.stats.static import teams
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Team

# Para atualizar os dados usar este comando: python scripts/team_data.py

def update_teams_in_db():
    db: Session = SessionLocal()
    try:
        nba_teams = teams.get_teams()

        for team_info in nba_teams:
            team_id = team_info['id']
            team_name = team_info['full_name']

            try:
                # Obter dados da equipa usando o endpoint TeamInfoCommon
                team_common = teaminfocommon.TeamInfoCommon(team_id)
                time.sleep(2)  # evitar rate limits

                team_df = team_common.get_data_frames()[0]
                data = team_df.iloc[0]

                # Verifica se a equipa já existe na base de dados
                db_team = db.query(Team).filter(Team.id == team_id).first()
                if not db_team:
                    db_team = Team(id=team_id)

                # Atualiza os dados da equipa, convertendo numpy.int64 para int
                db_team.name = data['TEAM_NAME']
                db_team.conference = data['TEAM_CONFERENCE']
                db_team.wins = int(data['W'])
                db_team.losses = int(data['L'])
                db_team.conf_rank = int(data['CONF_RANK'])

                db.add(db_team)
                db.commit()

                print(f"Atualizada equipa: {db_team.name}")

            except Exception as e:
                db.rollback()  # garante que a sessão continua funcional
                print(f"Erro ao buscar dados da equipa {team_name}: {e}")

    finally:
        db.close()

if __name__ == "__main__":
    update_teams_in_db()
