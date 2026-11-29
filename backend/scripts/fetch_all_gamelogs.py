"""
Script para buscar game logs de todos os jogadores da NBA na base de dados.
Uso: python scripts/fetch_all_gamelogs.py
"""
import sys
import os
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(dotenv_path="../../.env")
load_dotenv(dotenv_path="../.env")
load_dotenv()

from database import SessionLocal
from models import Player, PlayerGameLog
from nba_api.stats.endpoints import playergamelog

from services.season import current_season  # noqa: E402
from clients.nba_proxy import nba_api_kwargs  # noqa: E402
SEASON = current_season()


def fetch_gamelog_for_player(db, player_id: int, player_name: str):
    """
    Busca todos os game logs da season para um jogador e guarda na BD.
    """
    try:
        time.sleep(1.5)

        gamelog = playergamelog.PlayerGameLog(player_id=player_id, season=SEASON, **nba_api_kwargs())
        data_frames = gamelog.get_data_frames()

        if not data_frames or data_frames[0].empty:
            print(f"   Sem jogos na season {SEASON}")
            return 0

        df = data_frames[0]
        added = 0

        for _, row in df.iterrows():
            game_id = row['Game_ID']

            exists = db.query(PlayerGameLog).filter(
                PlayerGameLog.player_id == player_id,
                PlayerGameLog.game_id == game_id
            ).first()

            if exists:
                continue

            game_date_str = row['GAME_DATE']
            game_date = datetime.strptime(game_date_str, '%b %d, %Y')

            matchup = row['MATCHUP']
            opponent_abbr = None
            if ' @ ' in matchup:
                opponent_abbr = matchup.split(' @ ')[1].strip()
            elif ' vs. ' in matchup:
                opponent_abbr = matchup.split(' vs. ')[1].strip()

            pts = int(row['PTS'])
            ast = int(row['AST'])
            reb = int(row['REB'])

            # Parse minutes "36:20" -> 36.3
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
                stl=int(row['STL']),
                blk=int(row['BLK']),
                tov=int(row['TOV']),
                fg3m=int(row['FG3M']),
                pts_ast=pts + ast,
                pts_reb=pts + reb,
                ast_reb=ast + reb,
                pts_ast_reb=pts + ast + reb,
                opponent_team_abbr=opponent_abbr
            )
            db.add(log)
            added += 1

        db.commit()
        return added

    except Exception as e:
        print(f"   Erro: {e}")
        db.rollback()
        return 0


def main():
    print("=" * 60)
    print("FETCH ALL PLAYER GAME LOGS")
    print(f"Season: {SEASON}")
    print("=" * 60)

    db = SessionLocal()

    try:
        # Buscar todos os jogadores da BD
        all_players = db.query(Player).order_by(Player.name).all()
        print(f"\n{len(all_players)} jogadores na base de dados.")

        # Ver quais já têm game logs
        players_with_logs = db.query(PlayerGameLog.player_id).distinct().all()
        ids_with_logs = {pid[0] for pid in players_with_logs}

        missing = [p for p in all_players if p.id not in ids_with_logs]
        print(f"{len(ids_with_logs)} ja tem game logs, {len(missing)} faltam.\n")

        total_added = 0
        errors = 0

        for i, player in enumerate(all_players):
            player_id = player.id
            name = player.name

            status = "UPDATE" if player_id in ids_with_logs else "NEW"
            print(f"[{i+1}/{len(all_players)}] {name} ({status})...", end=" ")

            added = fetch_gamelog_for_player(db, player.id, name)
            if added > 0:
                print(f"+{added} jogos")
                total_added += added
            elif added == 0:
                print("OK (sem novos)")
            else:
                errors += 1

        print("\n" + "=" * 60)
        print(f"CONCLUIDO!")
        print(f"  {total_added} novos game logs adicionados")
        print(f"  {errors} erros")
        print("=" * 60)

    finally:
        db.close()


if __name__ == "__main__":
    main()
