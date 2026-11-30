"""Primeira instalação: carrega equipas, jogadores e jogos da época.

Só faz o que falta (pode correr-se mais do que uma vez). Precisa de acesso
ao stats.nba.com, por isso corre no worker:

    docker compose -f docker-compose.prod.yml --env-file .env.prod exec worker python -m scripts.bootstrap

Os jogadores demoram ~20 min (um pedido por jogador, com pausas para a NBA
não bloquear). Usa --force para recarregar tudo.
"""
import subprocess
import sys

from database import SessionLocal
from models import Game, Player, Team


def counts() -> tuple[int, int, int]:
    db = SessionLocal()
    try:
        return db.query(Team).count(), db.query(Player).count(), db.query(Game).count()
    finally:
        db.close()


def run(module: str) -> None:
    print(f"\n==> python -m {module}", flush=True)
    subprocess.run([sys.executable, "-m", module], check=True)


def main() -> None:
    force = "--force" in sys.argv
    teams, players, games = counts()
    print(f"Na BD: {teams} equipas, {players} jogadores, {games} jogos")

    if force or teams < 30 or players < 300:
        run("scripts.player_info_data")      # equipas + jogadores ativos
    if force or games < 100:
        run("scripts.fetch_games")           # jogos da época (com resultados)

    teams, players, games = counts()
    print(f"\nPronto: {teams} equipas, {players} jogadores, {games} jogos.")
    print("O worker trata do resto sozinho (gamelogs, resultados, props, jogos ao vivo).")


if __name__ == "__main__":
    main()
