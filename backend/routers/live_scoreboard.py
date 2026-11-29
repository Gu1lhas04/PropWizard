import re
from fastapi import APIRouter, HTTPException
from cache import CacheTimeout
from clients import nba_live
from database import SessionLocal

router = APIRouter()


@router.get("/live-scoreboard")
def get_live_scoreboard():
    """Return today's games using the NBA Live API (real-time scores and clock)."""
    try:
        data = nba_live.get_scoreboard()  # cache Redis (atualizada pelo worker)
    except (CacheTimeout, Exception):
        raise HTTPException(status_code=503, detail="Placar ao vivo indisponível de momento")
    games = data.get("scoreboard", {}).get("games", [])

    # Load teams from DB for images
    db = SessionLocal()
    from models import Team
    teams = db.query(Team).all()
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

    db.close()
    return {"games": result}
