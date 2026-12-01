import threading
import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional
import logging
import re
from cache import cache_get, cache_set

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

LINEUPS_CACHE_TTL = 30 * 60  # 30 minutos
_lineups_lock = threading.Lock()  # evita scraping duplicado em requests concorrentes


def scrape_nba_lineups(date_str: Optional[str] = None, force: bool = False) -> Dict[str, any]:
    """
    Scrape NBA lineups from Rotowire

    Args:
        date_str: Optional date string in format 'YYYY-MM-DD'. If None, fetches today's lineups.
        force: ignorar a cache e ir já à Rotowire (usado pelo worker a cada 5 min)

    Returns:
        Dictionary with game lineups data
    """
    cache_key = f"lineups:{date_str or 'today'}"
    cached = None if force else cache_get(cache_key)
    if cached:
        return cached

    with _lineups_lock:
        # Re-verificar depois de adquirir o lock — outra thread pode já ter populado
        cached = None if force else cache_get(cache_key)
        if cached:
            return cached

        url = "https://www.rotowire.com/basketball/nba-lineups.php"
        if date_str:
            url += f"?date={date_str}"

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            games_data = []

            # Find lineup boxes - Rotowire uses class "lineup__box"
            game_containers = soup.find_all('div', class_='lineup__box')

            logger.info(f"Found {len(game_containers)} lineup boxes")

            for container in game_containers:
                try:
                    game_data = parse_game_container(container)
                    if game_data and (game_data['away_players'] or game_data['home_players']):
                        games_data.append(game_data)
                except Exception as e:
                    logger.error(f"Error parsing game container: {e}")
                    continue

            result = {
                "date": date_str or "today",
                "games": games_data,
                "total_games": len(games_data)
            }
            cache_set(cache_key, result, LINEUPS_CACHE_TTL)
            return result

        except requests.RequestException as e:
            logger.error(f"Error fetching lineups: {e}")
            return {"error": str(e), "games": []}
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return {"error": str(e), "games": []}


def parse_game_container(container) -> Optional[Dict]:
    """Parse a single game container to extract lineup information"""
    try:
        game_data = {
            "away_team": None,
            "home_team": None,
            "away_players": [],
            "home_players": [],
            "game_time": None,
            # Rotowire marca o cinco inicial como "Confirmed Lineup" ou "Expected Lineup"
            "away_confirmed": None,
            "home_confirmed": None,
        }
        
        # Find team names - usually in elements with class containing "team" or "abbr"
        team_elements = container.find_all('div', class_=lambda x: x and 'lineup__abbr' in x if x else False)
        
        if not team_elements or len(team_elements) < 2:
            # Fallback: try to find team names in other elements
            team_elements = container.find_all(['a', 'span', 'div'], class_=lambda x: x and 'team' in x.lower() if x else False)
        
        if len(team_elements) >= 2:
            game_data["away_team"] = team_elements[0].get_text(strip=True)
            game_data["home_team"] = team_elements[1].get_text(strip=True)
            # Derive simple abbreviations (first three letters) for matching later
            away_abbr = game_data["away_team"][:3].lower() if game_data["away_team"] else ""
            home_abbr = game_data["home_team"][:3].lower() if game_data["home_team"] else ""
        
        # Find player sections - typically two sections (away and home)
        player_sections = container.find_all('ul', class_=lambda x: x and 'lineup__list' in x if x else False)
        
        if not player_sections:
            # Fallback: look for any ul or div that might contain players
            player_sections = container.find_all(['ul', 'div'], recursive=True)
            player_sections = [s for s in player_sections if s.find_all(['li', 'div'], class_=lambda x: x and 'player' in x.lower() if x else False)]
        
        # Parse players for each team
        away_players = []
        home_players = []
        # Use previously derived abbreviations (first three letters) for matching
        # If not set above, fallback to first three letters of team names
        # away_abbr = away_abbr if 'away_abbr' in locals() else (game_data["away_team"][:3].lower() if game_data.get("away_team") else "") # This line is now redundant
        # home_abbr = home_abbr if 'home_abbr' in locals() else (game_data["home_team"][:3].lower() if game_data.get("home_team") else "") # This line is now redundant
        
        # Only consider up to four sections (expected + may not play for each team)
        sections_to_process = player_sections[:4]
        total_sections = len(sections_to_process)
        
        for idx, section in enumerate(sections_to_process):
            # Determine if this section is Expected Lineup or May Not Play
            is_expected_lineup_section = True
            prev_sibling = section.find_previous_sibling()
            if prev_sibling:
                header_text = prev_sibling.get_text(strip=True).upper()
                if 'MAY NOT PLAY' in header_text or 'INJURED' in header_text:
                    is_expected_lineup_section = False

            # Determine team ownership by checking classes on the section itself
            belongs_to_away = False
            belongs_to_home = False

            # Check if the section has is-visit or is-home class
            section_classes = ' '.join(section.get('class', [])).lower()
            if 'is-visit' in section_classes or 'is-away' in section_classes:
                belongs_to_away = True
            elif 'is-home' in section_classes:
                belongs_to_home = True

            # If not found in section classes, check parent hierarchy
            if not belongs_to_away and not belongs_to_home:
                parent = section.parent
                search_depth = 0
                while parent and search_depth < 5:
                    parent_classes = ' '.join(parent.get('class', [])).lower()
                    if 'is-visit' in parent_classes or 'is-away' in parent_classes:
                        belongs_to_away = True
                        break
                    if 'is-home' in parent_classes:
                        belongs_to_home = True
                        break
                    parent = parent.parent
                    search_depth += 1

            # If still ambiguous, fallback to index split
            if not belongs_to_away and not belongs_to_home:
                if idx < total_sections / 2:
                    belongs_to_away = True
                else:
                    belongs_to_home = True

            players = parse_player_list(section, is_expected_lineup_section=is_expected_lineup_section)

            if is_expected_lineup_section:
                confirmed = lineup_confirmed(section)
                side = "away" if belongs_to_away else "home"
                if confirmed is not None and game_data.get(f"{side}_confirmed") is not True:
                    game_data[f"{side}_confirmed"] = confirmed

            if belongs_to_away:
                away_players.extend(players)
            elif belongs_to_home:
                home_players.extend(players)
        
        game_data["away_players"] = away_players
        game_data["home_players"] = home_players
        
        # Try to find game time
        time_element = container.find(['div', 'span', 'time'], class_=lambda x: x and ('time' in x.lower() or 'date' in x.lower()) if x else False)
        if time_element:
            game_data["game_time"] = time_element.get_text(strip=True)
        
        # Return if we found at least one team name
        if game_data["away_team"] or game_data["home_team"]:
            return game_data
        
        return None
        
    except Exception as e:
        logger.error(f"Error parsing game container: {e}")
        return None


def lineup_confirmed(section) -> Optional[bool]:
    """True com "Confirmed Lineup", False com "Expected Lineup", None se não houver indicação.

    Na Rotowire é o primeiro item da lista da equipa:
    <li class="lineup__status is-confirmed">Confirmed Lineup</li> (ou is-expected).
    """
    status = section.find(class_=lambda x: x and 'lineup__status' in x if x else False)
    if status is None:
        return None
    classes = ' '.join(status.get('class', [])).lower()
    text = status.get_text(strip=True).upper()
    if 'is-confirmed' in classes or 'CONFIRMED' in text:
        return True
    if 'is-expected' in classes or 'EXPECTED' in text:
        return False
    return None


def parse_player_list(player_list_element, is_expected_lineup_section=True) -> List[Dict]:
    """Parse a player list to extract player names, images, and statuses"""
    players = []

    try:
        # Find all player items - Rotowire uses class "lineup__player"
        player_items = player_list_element.find_all('li', class_=lambda x: x and 'lineup__player' in x if x else False)

        if not player_items:
            # Fallback: try to find any li elements
            player_items = player_list_element.find_all('li')

        logger.info(f"Found {len(player_items)} player items in section")

        # Count how many players with 100% we've seen (for is_expected_lineup)
        confirmed_player_count = 0

        for player_idx, item in enumerate(player_items):
            player_data = {
                "name": None,
                "position": None,
                "status": "confirmed",  # default status
                "is_starter": False,
                "image_url": None,
                "play_percentage": 100,  # default to 100% (expected to play)
                "is_expected_lineup": False  # Will be set later based on play_percentage
            }
            
            # Extract player image - usually in an img tag
            img_element = item.find('img')
            if img_element:
                # Try to get src or data-src
                player_data["image_url"] = img_element.get('src') or img_element.get('data-src')
            
            # Extract player name - usually in an <a> tag or element with class containing "name"
            name_element = item.find('a', class_=lambda x: x and 'lineup__player-name' in x if x else False)
            if not name_element:
                name_element = item.find('a')
            
            if name_element:
                # Try to get full name from title attribute first (to avoid ambiguity like "G. Antetokounmpo")
                title_name = name_element.get('title')
                if title_name:
                    player_data["name"] = title_name
                else:
                    player_data["name"] = name_element.get_text(strip=True)
                
                # Extract href for potential linking/ID extraction
                href = name_element.get('href')
                if href:
                     player_data["rotowire_url"] = href
            else:
                # Fallback: extract from text content
                text = item.get_text(strip=True)
                # Remove position info if present (e.g., "PG", "SG")
                text = re.sub(r'\b(PG|SG|SF|PF|C|G|F)\b', '', text).strip()
                if text:
                    player_data["name"] = text.split('\n')[0].strip()
            
            # Extract position
            pos_element = item.find('div', class_=lambda x: x and 'lineup__pos' in x if x else False)
            if pos_element:
                player_data["position"] = pos_element.get_text(strip=True)
            
            # Determine status and play percentage based on class names
            item_classes = ' '.join(item.get('class', [])).lower()
            
            # Check for play percentage classes (is-pct-play-0, is-pct-play-25, is-pct-play-50, is-pct-play-75, is-pct-play-100)
            if 'is-pct-play-0' in item_classes:
                player_data["play_percentage"] = 0
                player_data["status"] = "out"
            elif 'is-pct-play-25' in item_classes:
                player_data["play_percentage"] = 25
                player_data["status"] = "doubtful"
            elif 'is-pct-play-50' in item_classes:
                player_data["play_percentage"] = 50
                player_data["status"] = "questionable"
            elif 'is-pct-play-75' in item_classes:
                player_data["play_percentage"] = 75
                player_data["status"] = "questionable"
            elif 'is-pct-play-100' in item_classes:
                player_data["play_percentage"] = 100
                player_data["status"] = "confirmed"
            
            # Fallback: Check for injury/status indicators if no play percentage found
            if player_data["play_percentage"] == 100:  # Only if not already set by pct-play class
                if 'is-out' in item_classes or 'lineup__player--out' in item_classes:
                    player_data["status"] = "out"
                    player_data["play_percentage"] = 0
                elif 'is-questionable' in item_classes or 'is-gtd' in item_classes or 'lineup__player--questionable' in item_classes:
                    player_data["status"] = "questionable"
                    player_data["play_percentage"] = 50
                elif 'is-doubtful' in item_classes or 'lineup__player--doubtful' in item_classes:
                    player_data["status"] = "doubtful"
                    player_data["play_percentage"] = 25
                elif 'is-probable' in item_classes or 'lineup__player--probable' in item_classes:
                    player_data["status"] = "probable"
                    player_data["play_percentage"] = 75
            
            # Check for starter indicator
            if 'is-starter' in item_classes or 'lineup__player--starter' in item_classes:
                player_data["is_starter"] = True

            # Only add if we found a name
            if player_data["name"]:
                # Mark first 5 players with 100% play_percentage as expected lineup
                if confirmed_player_count < 5:
                    player_data["is_expected_lineup"] = True
                    player_data["is_starter"] = True
                    confirmed_player_count += 1

                players.append(player_data)
        
        # If we found players but none are marked as starters, mark first 5 as starters
        if players and not any(p["is_starter"] for p in players):
            for i in range(min(5, len(players))):
                players[i]["is_starter"] = True
        
    except Exception as e:
        logger.error(f"Error parsing player list: {e}")
    
    return players


def normalize_team_name(team_name: str) -> str:
    """Normalize team names for better matching"""
    # Comprehensive NBA team abbreviation to full name mapping
    team_mappings = {
        # Teams with location variations
        "LAL": "Los Angeles Lakers",
        "LAC": "Los Angeles Clippers",
        "LA": "Los Angeles",
        
        # All NBA teams
        "ATL": "Atlanta Hawks",
        "BOS": "Boston Celtics",
        "BKN": "Brooklyn Nets",
        "CHA": "Charlotte Hornets",
        "CHI": "Chicago Bulls",
        "CLE": "Cleveland Cavaliers",
        "DAL": "Dallas Mavericks",
        "DEN": "Denver Nuggets",
        "DET": "Detroit Pistons",
        "GSW": "Golden State Warriors",
        "HOU": "Houston Rockets",
        "IND": "Indiana Pacers",
        "MEM": "Memphis Grizzlies",
        "MIA": "Miami Heat",
        "MIL": "Milwaukee Bucks",
        "MIN": "Minnesota Timberwolves",
        "NOP": "New Orleans Pelicans",
        "NO": "New Orleans",
        "NYK": "New York Knicks",
        "NY": "New York",
        "OKC": "Oklahoma City Thunder",
        "ORL": "Orlando Magic",
        "PHI": "Philadelphia 76ers",
        "PHX": "Phoenix Suns",
        "POR": "Portland Trail Blazers",
        "SAC": "Sacramento Kings",
        "SAS": "San Antonio Spurs",
        "SA": "San Antonio",
        "TOR": "Toronto Raptors",
        "UTA": "Utah Jazz",
        "WAS": "Washington Wizards",
    }
    
    # Check if the team_name is an abbreviation
    team_upper = team_name.upper().strip()
    if team_upper in team_mappings:
        return team_mappings[team_upper]
    
    # Check if abbreviation is contained in the team name
    for abbr, full_name in team_mappings.items():
        if abbr in team_upper or team_upper in abbr:
            return full_name
    
    return team_name


def get_lineups_for_teams(away_team: str, home_team: str, date_str: Optional[str] = None) -> Dict:
    """
    Get lineups for a specific game by team names
    
    Args:
        away_team: Away team name or abbreviation
        home_team: Home team name or abbreviation
        date_str: Optional date string
    
    Returns:
        Dictionary with lineup data for the specific game
    """
    all_lineups = scrape_nba_lineups(date_str)
    
    # Normalize team names for comparison
    away_team_normalized = normalize_team_name(away_team).lower()
    home_team_normalized = normalize_team_name(home_team).lower()
    
    logger.info(f"Looking for game: {away_team} ({away_team_normalized}) @ {home_team} ({home_team_normalized})")
    logger.info(f"Found {len(all_lineups.get('games', []))} total games")
    
    for game in all_lineups.get("games", []):
        game_away = normalize_team_name(game.get("away_team", "")).lower()
        game_home = normalize_team_name(game.get("home_team", "")).lower()
        
        logger.info(f"Checking game: {game_away} @ {game_home}")
        
        # Check if team names match (partial match)
        away_match = (away_team_normalized in game_away or game_away in away_team_normalized or 
                     away_team.lower() in game_away or game_away in away_team.lower())
        home_match = (home_team_normalized in game_home or game_home in home_team_normalized or
                     home_team.lower() in game_home or game_home in home_team.lower())
        
        if away_match and home_match:
            logger.info(f"Found matching game!")
            return game
    
    logger.warning(f"No matching game found for {away_team} @ {home_team}")
    return {
        "away_team": away_team,
        "home_team": home_team,
        "away_players": [],
        "home_players": [],
        "error": "Game not found or lineups not available yet"
    }


if __name__ == "__main__":
    # Test the scraper
    result = scrape_nba_lineups()
    logger.info(f"Found {result.get('total_games', 0)} games")
    for game in result.get("games", [])[:2]:  # Print first 2 games
        logger.info(f"\n{game['away_team']} @ {game['home_team']}")
        logger.info(f"Away players ({len(game['away_players'])}): {[p['name'] for p in game['away_players'][:5]]}")
        logger.info(f"Home players ({len(game['home_players'])}): {[p['name'] for p in game['home_players'][:5]]}")
