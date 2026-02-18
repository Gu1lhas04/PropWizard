import logging
import re
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db, SessionLocal
from models import Bet, BetItem, Wallet, Player, Team, PlayerGameLog, User
from dependencies import get_current_user
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, date

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/bets", tags=["Bets"])

# Mapping market_key -> gamelog column (mirrors STAT_MAP from props.py)
MARKET_TO_COLUMN = {
    "player_points": "pts",
    "player_rebounds": "reb",
    "player_assists": "ast",
    "player_threes": "fg3m",
    "player_blocks": "blk",
    "player_steals": "stl",
    "player_points_rebounds_assists": "pts_ast_reb",
    "player_points_assists": "pts_ast",
    "player_points_rebounds": "pts_reb",
    "player_rebounds_assists": "ast_reb",
}

# Pydantic Models for Request
class BetItemSchema(BaseModel):
    player_id: int
    player_name: str
    stat_key: str
    stat_label: str
    line: float
    selection: str # "over" or "under"
    odds: float
    game_date: Optional[str] = None
    opponent_team_id: Optional[int] = None
    opponent_team_name: Optional[str] = None
    game_id: Optional[str] = None

class PlaceBetSchema(BaseModel):
    wager: float
    items: List[BetItemSchema]


@router.post("/place")
def place_bet(bet_data: PlaceBetSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. Check Balance
    wallet = db.query(Wallet).filter(Wallet.user_id == user.id).first()
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")

    if wallet.balance < bet_data.wager:
        raise HTTPException(status_code=400, detail="Insufficient funds")

    # 2. Calculate Total Odds (Parlay logic: multiply odds)
    total_odds = 1.0
    for item in bet_data.items:
        total_odds *= item.odds

    potential_payout = bet_data.wager * total_odds

    # 3. Create Bet
    new_bet = Bet(
        user_id=user.id,
        wager_amount=bet_data.wager,
        total_odds=total_odds,
        potential_payout=potential_payout,
        status="PENDING"
    )
    db.add(new_bet)
    db.commit()
    db.refresh(new_bet)

    # 4. Create Bet Items
    for item in bet_data.items:
        bet_item = BetItem(
            bet_id=new_bet.id,
            player_id=item.player_id,
            player_name=item.player_name,
            stat_key=item.stat_key,
            stat_label=item.stat_label,
            line=item.line,
            selection=item.selection.upper(),
            odds=item.odds,
            game_date=datetime.fromisoformat(item.game_date) if item.game_date else None,
            opponent_team_id=item.opponent_team_id,
            opponent_team_name=item.opponent_team_name,
            game_id=item.game_id
        )
        db.add(bet_item)

    # 5. Deduct Balance
    wallet.balance -= bet_data.wager
    db.add(wallet)

    db.commit()

    return {"message": "Bet placed successfully", "new_balance": wallet.balance, "bet_id": new_bet.id}


@router.get("/history")
def get_bet_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bets = db.query(Bet).filter(Bet.user_id == user.id).order_by(Bet.created_at.desc()).all()

    history = []
    for bet in bets:
        items_data = []
        for item in bet.items:
            # Fetch Player details
            player = db.query(Player).filter(Player.id == item.player_id).first()
            player_image = player.image if player else None

            # Use stored opponent info first, fall back to game log lookup
            opponent = item.opponent_team_name
            matchup = None

            if not opponent and item.game_date:
                log = db.query(PlayerGameLog).filter(
                    PlayerGameLog.player_id == item.player_id,
                    func.date(PlayerGameLog.game_date) == func.date(item.game_date)
                ).first()
                if log:
                    opponent = log.opponent_team_abbr
                    matchup = log.matchup

            # Fetch opponent team image
            opponent_image = None
            if item.opponent_team_id:
                opp_team = db.query(Team).filter(Team.id == item.opponent_team_id).first()
                if opp_team:
                    opponent_image = opp_team.image

            items_data.append({
                "player_id": item.player_id,
                "player_name": item.player_name,
                "player_image": player_image,
                "team_abbr": player.team.name if player and player.team else "N/A",
                "team_image": player.team.image if player and player.team else None,
                "opponent": opponent or "N/A",
                "opponent_image": opponent_image,
                "matchup": matchup,
                "stat_key": item.stat_key,
                "stat": item.stat_label,
                "line": item.line,
                "selection": item.selection,
                "odds": item.odds,
                "result": item.result,
                "game_date": item.game_date.isoformat() if item.game_date else None,
                "game_id": item.game_id,
            })

        history.append({
            "id": bet.id,
            "wager": bet.wager_amount,
            "odds": bet.total_odds,
            "payout": bet.potential_payout,
            "status": bet.status,
            "created_at": bet.created_at,
            "items": items_data
        })
    return history


# ---------------------------------------------------------------------------
# Grading logic (reusable from endpoint and scheduler)
# ---------------------------------------------------------------------------

def grade_pending_bets(db: Session) -> dict:
    """Grade all PENDING bets by comparing bet items against player game logs.

    Returns a summary dict with counts of graded/won/lost bets.
    """
    pending_bets = (
        db.query(Bet)
        .filter(Bet.status == "PENDING")
        .all()
    )

    graded = 0
    won = 0
    lost = 0

    for bet in pending_bets:
        all_graded = True
        any_lost = False

        for item in bet.items:
            # Skip items already graded from a previous run
            if item.result is not None:
                if item.result == "LOST":
                    any_lost = True
                continue

            # Resolve gamelog column from market_key stored in stat_key
            stat_column = MARKET_TO_COLUMN.get(item.stat_key)
            if stat_column is None:
                # Unknown market – cannot grade this item yet
                all_graded = False
                continue

            # Find matching game log (player_id + game_date)
            if item.game_date is None:
                all_graded = False
                continue

            gamelog = db.query(PlayerGameLog).filter(
                PlayerGameLog.player_id == item.player_id,
                func.date(PlayerGameLog.game_date) == func.date(item.game_date)
            ).first()

            if gamelog is None:
                # Game hasn't been played / stats not yet fetched
                all_graded = False
                continue

            stat_value = getattr(gamelog, stat_column, None)
            if stat_value is None:
                all_graded = False
                continue

            # Compare stat vs line
            if item.selection == "OVER":
                item.result = "WON" if stat_value > item.line else "LOST"
            elif item.selection == "UNDER":
                item.result = "WON" if stat_value < item.line else "LOST"
            else:
                # Unknown selection
                all_graded = False
                continue

            if item.result == "LOST":
                any_lost = True

        # Determine overall bet outcome
        if any_lost:
            bet.status = "LOST"
            graded += 1
            lost += 1
        elif all_graded:
            bet.status = "WON"
            graded += 1
            won += 1
            # Credit winnings to wallet
            wallet = db.query(Wallet).filter(Wallet.user_id == bet.user_id).first()
            if wallet:
                wallet.balance += bet.potential_payout
        # else: stays PENDING (some items still unresolved)

    db.commit()

    return {"graded": graded, "won": won, "lost": lost, "still_pending": len(pending_bets) - graded}


@router.post("/grade")
def grade_bets(db: Session = Depends(get_db)):
    """Manually trigger grading of all PENDING bets."""
    summary = grade_pending_bets(db)
    return {"message": "Grading complete", **summary}


@router.post("/{bet_id}/cancel")
def cancel_bet(bet_id: int, db: Session = Depends(get_db)):
    """Cancel a PENDING bet and refund the wager to the user's wallet."""
    bet = db.query(Bet).filter(Bet.id == bet_id).first()
    if not bet:
        raise HTTPException(status_code=404, detail="Bet not found")
    if bet.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Cannot cancel a bet with status {bet.status}")

    # Refund wager
    wallet = db.query(Wallet).filter(Wallet.user_id == bet.user_id).first()
    if wallet:
        wallet.balance += bet.wager_amount

    bet.status = "CANCELLED"
    db.commit()

    return {
        "message": "Bet cancelled",
        "bet_id": bet.id,
        "refunded": bet.wager_amount,
        "new_balance": wallet.balance if wallet else None,
    }


def run_grading_job():
    """Standalone function called by the background scheduler."""
    db = SessionLocal()
    try:
        summary = grade_pending_bets(db)
        logger.info("Scheduled grading complete: %s", summary)
    except Exception:
        logger.exception("Error during scheduled grading")
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Live stats for pending bets (notification polling)
# ---------------------------------------------------------------------------

# Map stat_key (market_key) to the live boxscore field names
LIVE_STAT_FIELDS = {
    "player_points": "points",
    "player_rebounds": "reboundsTotal",
    "player_assists": "assists",
    "player_threes": "threePointersMade",
    "player_blocks": "blocks",
    "player_steals": "steals",
}


def _extract_live_stats(stats: dict) -> dict:
    """Extract relevant stats from a live boxscore player statistics dict."""
    pts = stats.get("points", 0)
    reb = stats.get("reboundsTotal", 0)
    ast = stats.get("assists", 0)
    stl = stats.get("steals", 0)
    blk = stats.get("blocks", 0)
    fg3m = stats.get("threePointersMade", 0)
    return {
        "pts": pts,
        "reb": reb,
        "ast": ast,
        "stl": stl,
        "blk": blk,
        "fg3m": fg3m,
        "pts_ast": pts + ast,
        "pts_reb": pts + reb,
        "ast_reb": ast + reb,
        "pts_ast_reb": pts + ast + reb,
    }


@router.get("/live-stats")
def get_live_stats(
    player_ids: str = Query(..., description="Comma-separated player IDs"),
    game_ids: str = Query(..., description="Comma-separated NBA game IDs"),
):
    """Return live boxscore stats for given players in given games."""
    from nba_api.live.nba.endpoints import boxscore

    pid_set = {int(p) for p in player_ids.split(",") if p.strip()}
    gid_list = [g.strip() for g in game_ids.split(",") if g.strip()]

    result: dict = {}

    for gid in set(gid_list):
        try:
            box = boxscore.BoxScore(game_id=gid)
            data = box.get_dict()
            game_info = data.get("game", {})
            game_status = game_info.get("gameStatus", 1)

            for team_key in ("homeTeam", "awayTeam"):
                team_data = game_info.get(team_key, {})
                for p in team_data.get("players", []):
                    person_id = p.get("personId")
                    if person_id in pid_set:
                        stats = p.get("statistics", {})
                        result[str(person_id)] = {
                            **_extract_live_stats(stats),
                            "game_id": gid,
                            "game_status": game_status,
                            "period": game_info.get("period", 0),
                            "clock": game_info.get("gameClock", ""),
                            "player_name": f"{p.get('firstName', '')} {p.get('familyName', '')}".strip(),
                        }
        except Exception as e:
            logger.warning("Failed to fetch boxscore for game %s: %s", gid, e)
            continue

    return result
