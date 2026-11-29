import logging
"""
Script para buscar props de jogadores via scraping e guardar na base de dados.
Uso: python scripts/fetch_props.py
"""
import sys
import os
import re
from datetime import datetime

# Adicionar o diretório pai ao path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(dotenv_path="../../.env")
load_dotenv(dotenv_path="../.env")
load_dotenv()

from sqlalchemy.orm import Session
from database import SessionLocal
from models import PlayerProp, Player
from services.props_scraper import buscar_jogos_validos, extrair_props_do_jogo


def american_to_decimal(american_odds: int) -> float:
    """
    Converte odds americanas para decimais.
    Ex: -110 -> 1.91, +150 -> 2.50
    """
    if american_odds >= 100:
        return round(1 + (american_odds / 100), 2)
    else:
        return round(1 + (100 / abs(american_odds)), 2)


def parse_odds_string(odds_str: str) -> tuple[float | None, float | None]:
    """
    Parseia string como "o10.5 -115", "O 25.5 -110", "Over 25.5 -110"
    Retorna (line, decimal_odds) ou (None, None) se falhar
    """
    if not odds_str or odds_str.strip() == '-':
        return None, None

    # Pattern: o/u/O/U/Over/Under seguido de número (com ou sem espaço) e odds
    # Exemplos: "o10.5 -115", "O 25.5 -110", "Over 25.5 -110"
    match = re.search(r'[oOuU](?:ver|nder)?\s*([\d.]+)\s*([+-]?\d+)', odds_str)
    if match:
        line = float(match.group(1))
        american_odds = int(match.group(2))
        decimal_odds = american_to_decimal(american_odds)
        return line, decimal_odds

    # Pattern 2: Só número (linha) e odds, sem O/U
    match = re.search(r'([\d.]+)\s+([+-]\d+)', odds_str)
    if match:
        line = float(match.group(1))
        american_odds = int(match.group(2))
        decimal_odds = american_to_decimal(american_odds)
        return line, decimal_odds

    return None, None


def normalize_market_name(market: str) -> str:
    """
    Converte nomes de mercado para formato consistente.
    IMPORTANTE: Verificar mercados compostos PRIMEIRO (mais específicos)
    """
    market_lower = market.lower().strip()

    # Mercados compostos primeiro (ordem do mais específico para menos)
    composite_mapping = [
        # Triplos
        ('points and rebounds and assists', 'player_points_rebounds_assists'),
        ('pts + reb + ast', 'player_points_rebounds_assists'),
        # Duplos
        ('points and rebounds', 'player_points_rebounds'),
        ('pts + reb', 'player_points_rebounds'),
        ('points and assists', 'player_points_assists'),
        ('pts + ast', 'player_points_assists'),
        ('rebounds and assists', 'player_rebounds_assists'),
        ('reb + ast', 'player_rebounds_assists'),
    ]

    for pattern, value in composite_mapping:
        if pattern in market_lower:
            return value

    # Mercados simples (só depois de verificar os compostos)
    simple_mapping = [
        ('points scored', 'player_points'),
        ('total points', 'player_points'),
        ('points', 'player_points'),
        ('total rebounds', 'player_rebounds'),
        ('rebounds', 'player_rebounds'),
        ('total assists', 'player_assists'),
        ('assists', 'player_assists'),
        ('3-pointers made', 'player_threes'),
        ('three pointers', 'player_threes'),
        ('3-pointers', 'player_threes'),
        ('threes', 'player_threes'),
        ('3pm', 'player_threes'),
        ('steals', 'player_steals'),
        ('blocks', 'player_blocks'),
        ('turnovers', 'player_turnovers'),
    ]

    for pattern, value in simple_mapping:
        if pattern in market_lower:
            return value

    # Fallback: converter para snake_case
    return 'player_' + market_lower.replace(' ', '_').replace('-', '_').replace('+', '_')


def find_player_id(db: Session, player_name: str) -> int | None:
    """
    Tenta encontrar o player_id na base de dados pelo nome.
    """
    # Match exacto
    player = db.query(Player).filter(Player.name == player_name).first()
    if player:
        return player.id

    # Match parcial
    player = db.query(Player).filter(Player.name.ilike(f"%{player_name}%")).first()
    if player:
        return player.id

    # Último nome
    parts = player_name.split()
    if len(parts) > 1:
        last_name = parts[-1]
        player = db.query(Player).filter(Player.name.ilike(f"%{last_name}%")).first()
        if player:
            return player.id

    return None


def save_props_to_db(props_data: list[dict]):
    """
    Guarda os dados das props na base de dados (UPSERT).
    """
    db = SessionLocal()

    # Primeiro, agregar dados para remover duplicados (mantém o último)
    props_map = {}
    markets_found = set()

    for prop in props_data:
        player_name = prop.get('Jogador', '').strip()
        market = prop.get('Mercado', '')
        over_str = prop.get('Over', '')
        under_str = prop.get('Under', '')

        if not player_name or not market:
            continue

        markets_found.add(market)
        market_key = normalize_market_name(market)

        # Parsear Over e Under
        over_line, over_odds = parse_odds_string(over_str)
        under_line, under_odds = parse_odds_string(under_str)

        # Usar a linha (normalmente são iguais)
        line = over_line or under_line

        if line is None:
            logger.warning(f"   ⚠️ Não consegui parsear: {player_name} - {market} | Over: '{over_str}' | Under: '{under_str}'")
            continue

        # Chave única
        key = (player_name, market_key)
        props_map[key] = {
            'line': line,
            'over_odds': over_odds,
            'under_odds': under_odds
        }

    logger.info(f"   -> {len(props_map)} props únicas (removidos {len(props_data) - len(props_map)} duplicados)")

    # Debug: mostrar mercados encontrados e seus mapeamentos
    logger.info("\n📋 Mercados encontrados:")
    for market in sorted(markets_found):
        logger.info(f"   '{market}' -> '{normalize_market_name(market)}'")

    try:
        for (player_name, market_key), data in props_map.items():
            player_id = find_player_id(db, player_name)

            existing = db.query(PlayerProp).filter(
                PlayerProp.player_name == player_name,
                PlayerProp.market_key == market_key
            ).first()

            if existing:
                existing.player_id = player_id
                existing.line = data['line']
                existing.over_odds = data['over_odds']
                existing.under_odds = data['under_odds']
            else:
                db.add(PlayerProp(
                    player_name=player_name,
                    market_key=market_key,
                    player_id=player_id,
                    line=data['line'],
                    over_odds=data['over_odds'],
                    under_odds=data['under_odds']
                ))

        db.commit()
        logger.info(f"\n✅ Guardados {len(props_map)} registos")

    except Exception as e:
        db.rollback()
        logger.warning(f"❌ Erro ao guardar: {e}")
        raise
    finally:
        db.close()


def main():
    logger.info("="*60)
    logger.info("🏀 FETCH PLAYER PROPS")
    logger.info("="*60)

    # 1. Buscar jogos válidos
    logger.info("\n📡 A buscar jogos disponíveis...")
    links = buscar_jogos_validos()

    if not links:
        logger.warning("❌ Nenhum jogo válido encontrado.")
        return

    logger.info(f"\n🎯 Encontrados {len(links)} jogos. A extrair props...")

    # 2. Extrair props de cada jogo
    all_props = []
    for link in links:
        props = extrair_props_do_jogo(link)
        all_props.extend(props)
        logger.info(f"   -> Extraídas {len(props)} props")

    if not all_props:
        logger.warning("❌ Nenhuma prop encontrada.")
        return

    logger.info(f"\n📊 Total: {len(all_props)} props extraídas")

    # 3. Guardar na base de dados
    logger.info("\n💾 A guardar na base de dados...")
    save_props_to_db(all_props)

    logger.info("\n" + "="*60)
    logger.info("✅ CONCLUÍDO!")
    logger.info("="*60)


def run_props_scrape_job():
    """Scheduler job: chama o main() do fetch_props. Corre de 30 em 30 minutos."""
    import logging
    logging.getLogger(__name__).info("Props scrape job: a iniciar...")
    try:
        main()
        # Invalidar cache da análise após atualizar props
        from cache import cache_delete_pattern
        cache_delete_pattern("analysis:*")
        logging.getLogger(__name__).info("Props scrape job: cache de análise invalidada.")
    except Exception:
        logging.getLogger(__name__).exception("Props scrape job: erro inesperado.")


if __name__ == "__main__":
    main()
