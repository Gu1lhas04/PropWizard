"""Liga os nomes dos lineups (scraping) aos jogadores da BD."""
from difflib import SequenceMatcher


def find_matching_player(player_name: str, db_players_list):
    """Find the best matching player from database using fuzzy matching"""
    best_match = None
    best_ratio = 0.0

    # Normalize the scraped name
    normalized_scraped = player_name.lower().strip()

    for db_player in db_players_list:
        # Use 'name' field from database
        db_name = db_player.name.lower().strip()

        # Calculate similarity ratio
        ratio = SequenceMatcher(None, normalized_scraped, db_name).ratio()

        # Also check if scraped name is a shortened version (e.g., "J. Miller" vs "Jordan Miller")
        # Split names and check initials
        scraped_parts = normalized_scraped.split()
        db_parts = db_name.split()

        # Boost ratio if last names match exactly
        if scraped_parts and db_parts and scraped_parts[-1] == db_parts[-1]:
            ratio += 0.3

        if ratio > best_ratio:
            best_ratio = ratio
            best_match = db_player

    # Only return match if confidence is high enough (>= 0.6)
    return best_match if best_ratio >= 0.6 else None


def enrich_lineups(lineups_data: dict, db_players: list) -> dict:
    """Acrescenta player_id, image_url e db_name a cada jogador encontrado."""
    for team_key in ['away_players', 'home_players']:
        if team_key in lineups_data:
            for player in lineups_data[team_key]:
                matched_player = find_matching_player(player['name'], db_players)
                if matched_player:
                    player['player_id'] = matched_player.id
                    player['image_url'] = matched_player.image
                    player['db_name'] = matched_player.name
    return lineups_data
