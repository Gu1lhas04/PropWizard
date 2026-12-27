import time

from nba_api.stats.endpoints import teaminfocommon
from nba_api.stats.static import teams


def test_team_info_common():
    nba_teams = teams.get_teams()

    for team_info in nba_teams[:3]:  # testar só primeiras 3 equipas
        team_id = team_info['id']
        team_name = team_info['full_name']

        try:
            # Buscar dados da equipa
            team_common = teaminfocommon.TeamInfoCommon(team_id)
            time.sleep(0.6)  # evitar rate limits
            team_df = team_common.get_data_frames()[0]
            team_data = team_df.iloc[0]

            print(f"Equipe: {team_data['TEAM_NAME']} ({team_data['TEAM_CITY']})")
            print(f"  Conferência: {team_data['TEAM_CONFERENCE']}")
            print(f"  Divisão: {team_data['TEAM_DIVISION']}")
            print(f"  Record: {team_data['W']}-{team_data['L']} | Pct: {team_data['PCT']}")
            print(f"  Posição na divisão: {team_data['DIV_RANK']} | Posição na conferência: {team_data['CONF_RANK']}")
            print("-" * 50)

        except Exception as e:
            print(f"Erro ao buscar dados da equipa {team_name}: {e}")

if __name__ == "__main__":
    test_team_info_common()
