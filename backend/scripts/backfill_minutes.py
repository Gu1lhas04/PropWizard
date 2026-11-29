"""
Backfill: preenche a coluna 'min' nos game logs existentes que têm min=NULL.
Busca os dados à NBA API por jogador e actualiza os registos na BD.

Uso: python scripts/backfill_minutes.py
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


def parse_minutes(raw_min) -> float | None:
    try:
        if isinstance(raw_min, str) and ':' in raw_min:
            parts = raw_min.split(':')
            return round(int(parts[0]) + int(parts[1]) / 60, 1)
        return round(float(raw_min), 1)
    except Exception:
        return None


def backfill_player(db, player_id: int) -> int:
    """Busca gamelogs da API e actualiza min nos registos existentes."""
    try:
        time.sleep(1.5)

        gamelog = playergamelog.PlayerGameLog(player_id=player_id, season=SEASON, **nba_api_kwargs())
        data_frames = gamelog.get_data_frames()

        if not data_frames or data_frames[0].empty:
            return 0

        df = data_frames[0]
        # Mapear game_id -> MIN
        min_map = {}
        for _, row in df.iterrows():
            min_map[row['Game_ID']] = parse_minutes(row['MIN'])

        # Buscar logs sem minutos
        logs = db.query(PlayerGameLog).filter(
            PlayerGameLog.player_id == player_id,
            PlayerGameLog.min.is_(None)
        ).all()

        updated = 0
        for log in logs:
            if log.game_id in min_map and min_map[log.game_id] is not None:
                log.min = min_map[log.game_id]
                updated += 1

        if updated:
            db.commit()
        return updated

    except Exception as e:
        print(f"   Erro: {e}")
        db.rollback()
        return 0


def main():
    print("=" * 60)
    print("BACKFILL MINUTES — player_game_logs")
    print(f"Season: {SEASON}")
    print("=" * 60)

    db = SessionLocal()

    try:
        # Jogadores que têm logs sem minutos
        player_ids = (
            db.query(PlayerGameLog.player_id)
            .filter(PlayerGameLog.min.is_(None))
            .distinct()
            .all()
        )
        player_ids = [pid[0] for pid in player_ids]

        if not player_ids:
            print("\nTodos os logs já têm minutos. Nada a fazer.")
            return

        players = db.query(Player).filter(Player.id.in_(player_ids)).order_by(Player.name).all()
        print(f"\n{len(players)} jogadores com logs sem minutos.\n")

        total_updated = 0

        for i, player in enumerate(players):
            print(f"[{i+1}/{len(players)}] {player.name}...", end=" ")
            updated = backfill_player(db, player.id)
            if updated > 0:
                print(f"{updated} logs actualizados")
                total_updated += updated
            else:
                print("sem alterações")

        print("\n" + "=" * 60)
        print(f"CONCLUIDO! {total_updated} logs actualizados com minutos.")
        print("=" * 60)

    finally:
        db.close()


if __name__ == "__main__":
    main()
