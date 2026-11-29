"""Transforma as respostas da NBA Live API no formato que o frontend usa.

Funções puras (sem BD nem rede) — fáceis de testar.
"""
import re


def format_boxscore(data: dict, game_id, nba_game_id: str, fallback_status: str) -> dict:
    game_info = data.get("game", {})

    # Helper to process players
    def process_players(players_data):
        processed = []
        for p in players_data:
            stats = p.get("statistics", {})

            # Parse minutes (PT24M10.00S -> 24:10)
            minutes_str = stats.get("minutes", "PT00M00.00S")
            formatted_minutes = "00:00"
            match = re.search(r'PT(\d+)M(\d+)\.', minutes_str)
            if match:
                formatted_minutes = f"{match.group(1)}:{match.group(2)}"

            processed.append({
                "personId": p.get("personId"),
                "name": f"{p.get('firstName')} {p.get('familyName')}",
                "jerseyNum": p.get("jerseyNum"),
                "position": p.get("position"),
                "starter": str(p.get("starter", "0")) == "1",
                "oncourt": str(p.get("oncourt", "0")) == "1",
                "played": str(p.get("played", "0")) == "1",
                "status": p.get("status"),
                "notPlayingReason": p.get("notPlayingReason"),
                "notPlayingDescription": p.get("notPlayingDescription"),

                # Stats
                "minutes": formatted_minutes,
                "points": stats.get("points", 0),
                "rebounds": stats.get("reboundsTotal", 0),
                "reboundsOffensive": stats.get("reboundsOffensive", 0),
                "reboundsDefensive": stats.get("reboundsDefensive", 0),
                "assists": stats.get("assists", 0),
                "steals": stats.get("steals", 0),
                "blocks": stats.get("blocks", 0),
                "turnovers": stats.get("turnovers", 0),
                "fouls": stats.get("foulsPersonal", 0),

                # Shooting
                "fgM": stats.get("fieldGoalsMade", 0),
                "fgA": stats.get("fieldGoalsAttempted", 0),
                "fgPct": stats.get("fieldGoalsPercentage", 0.0),
                "fg3M": stats.get("threePointersMade", 0),
                "fg3A": stats.get("threePointersAttempted", 0),
                "fg3Pct": stats.get("threePointersPercentage", 0.0),
                "ftM": stats.get("freeThrowsMade", 0),
                "ftA": stats.get("freeThrowsAttempted", 0),
                "ftPct": stats.get("freeThrowsPercentage", 0.0),
            })
        return processed

    home_team_data = game_info.get("homeTeam", {})
    away_team_data = game_info.get("awayTeam", {})

    return {
        "game_id": game_id,
        "nba_game_id": nba_game_id,
        "status": game_info.get("gameStatusText", fallback_status),
        "period": game_info.get("period", 0),
        "clock": game_info.get("gameClock", ""),
        "home_team": {
            "teamId": home_team_data.get("teamId"),
            "name": f"{home_team_data.get('teamCity')} {home_team_data.get('teamName')}",
            "score": home_team_data.get("score", 0),
            "players": process_players(home_team_data.get("players", []))
        },
        "away_team": {
            "teamId": away_team_data.get("teamId"),
            "name": f"{away_team_data.get('teamCity')} {away_team_data.get('teamName')}",
            "score": away_team_data.get("score", 0),
            "players": process_players(away_team_data.get("players", []))
        }
    }


def extract_shots(data: dict) -> list:
    actions = data.get('game', {}).get('actions', [])

    shots = []
    for action in actions:
        if action.get('isFieldGoal') == 1 and action.get('x') is not None:
            shots.append({
                "personId": action.get("personId"),
                "playerName": action.get("playerNameI"),
                "teamId": action.get("teamId"),
                "x": action.get("x"),
                "y": action.get("y"),
                "shotResult": action.get("shotResult"),
                "actionType": action.get("actionType"),
                "subType": action.get("subType"),
                "period": action.get("period"),
                "clock": action.get("clock"),
                "description": action.get("description")
            })
    return shots


def format_live_plays(data: dict) -> list:
    actions = data.get('game', {}).get('actions', [])

    plays = []
    for action in actions:
        # Extract basic info for all plays
        play_data = {
            "actionNumber": action.get("actionNumber"),
            "period": action.get("period"),
            "clock": action.get("clock"),
            "timeActual": action.get("timeActual"),
            "teamId": action.get("teamId"),
            "teamTricode": action.get("teamTricode"),
            "personId": action.get("personId"),
            "playerName": action.get("playerName"),
            "playerNameI": action.get("playerNameI"),
            "actionType": action.get("actionType"),
            "subType": action.get("subType"),
            "descriptor": action.get("descriptor"),
            "description": action.get("description"),
            "scoreHome": action.get("scoreHome"),
            "scoreAway": action.get("scoreAway"),
        }

        # Add shot-specific data (Field Goals)
        if action.get('isFieldGoal') == 1:
            play_data.update({
                "isFieldGoal": True,
                "shotResult": action.get("shotResult"),
                "x": action.get("x"),
                "y": action.get("y"),
                "shotDistance": action.get("shotDistance"),
                "pointsTotal": action.get("pointsTotal"),
            })

        # Add Free Throw data
        if action.get('actionType') == 'freethrow' or (action.get('subType') and 'free throw' in str(action.get('subType')).lower()):
             # Fallback: Check description if shotResult is missing or ambiguous
             shot_result = action.get("shotResult")
             if not shot_result:
                 desc = (action.get("description") or "") + (action.get("descriptor") or "")
                 if "Miss" in desc or "MISS" in desc:
                     shot_result = "Missed"
                 else:
                     shot_result = "Made"

             play_data.update({
                "shotResult": shot_result,
                "pointsTotal": action.get("pointsTotal"),
            })

        # Add assist information
        if action.get("assistPersonId"):
            play_data.update({
                "assistPersonId": action.get("assistPersonId"),
                "assistPlayerNameInitial": action.get("assistPlayerNameInitial"),
                "assistTotal": action.get("assistTotal"),
            })

        # Add rebound information
        if action.get("reboundTotal") is not None:
            play_data.update({
                "isRebound": True,
                "reboundTotal": action.get("reboundTotal"),
                "reboundDefensiveTotal": action.get("reboundDefensiveTotal"),
                "reboundOffensiveTotal": action.get("reboundOffensiveTotal"),
            })

        # Add steal information
        if action.get("stealPersonId"):
            play_data.update({
                "isSteal": True,
                "stealPersonId": action.get("stealPersonId"),
                "stealPlayerName": action.get("stealPlayerName"),
            })

        # Add block information
        if action.get("blockPersonId"):
            play_data.update({
                "isBlock": True,
                "blockPersonId": action.get("blockPersonId"),
                "blockPlayerName": action.get("blockPlayerName"),
            })

        # Add turnover information
        if action.get("turnover") or action.get("actionType") == "turnover":
            play_data.update({
                "isTurnover": True,
                "turnoverTotal": action.get("turnoverTotal"),
            })

        plays.append(play_data)
    return plays


def format_v2_plays(data: dict) -> list:
    """playbyplayv2 (jogos antigos) convertido para o mesmo formato do live."""
    result_sets = data.get('resultSets', [])
    if not result_sets:
        raise Exception("No data found in playbyplayv2")

    headers = result_sets[0]['headers']
    row_set = result_sets[0]['rowSet']

    # Helper to get value by header name
    def get_val(row, header):
        try:
            idx = headers.index(header)
            return row[idx]
        except ValueError:
            return None

    plays = []
    for row in row_set:
        # Map v2 data to our format
        # EVENTMSGTYPE: 1=Make, 2=Miss, 3=Free Throw, 4=Rebound, 5=Turnover, 6=Foul, 8=Substitution, 9=Timeout, 10=Jump Ball, 12=Start Period, 13=End Period
        event_type = get_val(row, 'EVENTMSGTYPE')
        action_type = get_val(row, 'EVENTMSGACTIONTYPE')

        # Determine shot result
        shot_result = None
        if event_type == 1: shot_result = "Made"
        elif event_type == 2: shot_result = "Missed"
        elif event_type == 3:
            # For FTs, we need to check SCORE change or description, but v2 doesn't give easy "Made/Missed"
            # Usually EVENTMSGTYPE 3 is FT. 
            # We can infer from score change if we tracked it, but simpler:
            # Check HOMEDESCRIPTION or VISITORDESCRIPTION for "MISS"
            desc = (get_val(row, 'HOMEDESCRIPTION') or "") + (get_val(row, 'VISITORDESCRIPTION') or "")
            shot_result = "Missed" if "MISS" in desc else "Made"

        play_data = {
            "actionNumber": get_val(row, 'EVENTNUM'),
            "period": get_val(row, 'PERIOD'),
            "clock": get_val(row, 'PCTIMESTRING'), # Format: "11:23"
            "timeActual": None, # Not available in v2
            "teamId": get_val(row, 'PLAYER1_TEAM_ID'), # Usually player 1's team
            "teamTricode": get_val(row, 'PLAYER1_TEAM_ABBREVIATION'),
            "personId": get_val(row, 'PLAYER1_ID'),
            "playerName": get_val(row, 'PLAYER1_NAME'),
            "playerNameI": get_val(row, 'PLAYER1_NAME'), # Use full name as fallback
            "actionType": "freethrow" if event_type == 3 else ("turnover" if event_type == 5 else str(event_type)),
            "subType": None,
            "descriptor": None,
            "description": (get_val(row, 'HOMEDESCRIPTION') or "") + " " + (get_val(row, 'VISITORDESCRIPTION') or ""),
            "scoreHome": get_val(row, 'SCORE') and get_val(row, 'SCORE').split(' - ')[1] if get_val(row, 'SCORE') else None,
            "scoreAway": get_val(row, 'SCORE') and get_val(row, 'SCORE').split(' - ')[0] if get_val(row, 'SCORE') else None,
        }

        # Field Goals
        if event_type in [1, 2]:
            play_data.update({
                "isFieldGoal": True,
                "shotResult": shot_result,
                "pointsTotal": 2 if "3PT" not in str(get_val(row, 'HOMEDESCRIPTION') or "") + str(get_val(row, 'VISITORDESCRIPTION') or "") else 3
            })
            # Check for 3PT
            desc = (get_val(row, 'HOMEDESCRIPTION') or "") + (get_val(row, 'VISITORDESCRIPTION') or "")
            if "3PT" in desc:
                play_data["actionType"] = "3pt"

        # Free Throws
        if event_type == 3:
            play_data.update({
                "shotResult": shot_result,
                "pointsTotal": 1
            })

        # Assists (Player 2 is usually the assister on a make)
        if event_type == 1 and get_val(row, 'PLAYER2_ID'):
             play_data.update({
                "assistPersonId": get_val(row, 'PLAYER2_ID'),
                "assistPlayerNameInitial": get_val(row, 'PLAYER2_NAME'),
            })

        # Rebounds
        if event_type == 4:
            play_data.update({
                "isRebound": True,
                "reboundTotal": 1 # Placeholder
            })

        # Steals (Player 2 steals from Player 1 on Turnover type 5)
        # Actually in v2: Turnover is type 5. Player 1 commits turnover. Player 2 (if present) steals.
        if event_type == 5:
            play_data.update({
                "isTurnover": True,
            })
            if get_val(row, 'PLAYER2_ID'):
                 play_data.update({
                    "isSteal": True, # This action is ALSO a steal for player 2
                    "stealPersonId": get_val(row, 'PLAYER2_ID'),
                    "stealPlayerName": get_val(row, 'PLAYER2_NAME'),
                })

        # Blocks (Player 3 blocks Player 1 on Miss type 2?) 
        # V2 is tricky for blocks. Usually in description "BLOCK (Player Name)"
        if event_type == 2 and get_val(row, 'PLAYER3_ID'):
             play_data.update({
                "isBlock": True,
                "blockPersonId": get_val(row, 'PLAYER3_ID'),
                "blockPlayerName": get_val(row, 'PLAYER3_NAME'),
            })

        plays.append(play_data)
    return plays


def format_scoreboard(data: dict, teams: list) -> dict:
    """Placar ao vivo (NBA Live API) com as imagens das equipas da BD."""
    games = data.get("scoreboard", {}).get("games", [])

    teams_by_name = {}
    for t in teams:
        teams_by_name[t.name] = t

    def find_team_db(city: str, name: str) -> object | None:
        full = f"{city} {name}"
        if full in teams_by_name:
            return teams_by_name[full]
        for t in teams:
            if t.name in full or full in t.name:
                return t
        return None

    def format_clock(game_clock: str, period: int) -> str:
        """Convert PT01M18.00S to 'Q2 1:18'. Show 'Halftime' at end of Q2."""
        match = re.search(r"PT(\d+)M([\d.]+)S", game_clock or "")
        if match:
            mins = int(match.group(1))
            secs = int(float(match.group(2)))
            if period == 2 and mins == 0 and secs == 0:
                return "Halftime"

        if period <= 4:
            period_label = f"Q{period}"
        else:
            ot_num = period - 4
            period_label = f"OT{ot_num}" if ot_num > 1 else "OT"

        if match:
            minutes = match.group(1)
            seconds = str(int(float(match.group(2)))).zfill(2)
            return f"{period_label} {minutes}:{seconds}"
        return period_label

    result = []
    for g in games:
        home = g.get("homeTeam", {})
        away = g.get("awayTeam", {})

        game_status = g.get("gameStatus", 1)
        period = g.get("period", 0)
        game_clock = g.get("gameClock", "")

        # Build status text
        game_time_utc = g.get("gameTimeUTC") or ""
        if game_status == 2:
            status_text = format_clock(game_clock, period)
        elif game_status == 3:
            status_text = "Final"
        elif game_status == 1 and game_time_utc:
            # Scheduled: send UTC time as ISO so frontend can format locally
            status_text = f"SCHEDULED:{game_time_utc}"
        else:
            status_text = (g.get("gameStatusText") or "").strip()

        home_name = f"{home.get('teamCity', '')} {home.get('teamName', '')}".strip()
        away_name = f"{away.get('teamCity', '')} {away.get('teamName', '')}".strip()

        home_db = find_team_db(home.get("teamCity", ""), home.get("teamName", ""))
        away_db = find_team_db(away.get("teamCity", ""), away.get("teamName", ""))

        home_score = home.get("score", 0) if game_status >= 2 else None
        away_score = away.get("score", 0) if game_status >= 2 else None

        result.append({
            "id": int(g.get("gameId", 0)),
            "nba_game_id": g.get("gameId"),
            "game_date": g.get("gameTimeUTC") or g.get("gameEt") or "",
            "status": status_text,
            "game_status_id": game_status,
            "live_period": period,
            "live_clock": game_clock,
            "home_team": home_name,
            "home_team_tricode": home.get("teamTricode", ""),
            "home_team_id": home_db.id if home_db else 0,
            "home_team_image": home_db.image if home_db else None,
            "home_score": home_score,
            "visitor_team": away_name,
            "visitor_team_tricode": away.get("teamTricode", ""),
            "visitor_team_id": away_db.id if away_db else 0,
            "visitor_team_image": away_db.image if away_db else None,
            "visitor_score": away_score,
        })

    return {"games": result}
