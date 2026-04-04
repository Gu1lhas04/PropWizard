"""Add missing indexes to improve query performance."""
from database import engine
from sqlalchemy import text

indexes = [
    ("ix_player_game_logs_player_id", "player_game_logs", "player_id"),
    ("ix_games_home_team_id",         "games",            "home_team_id"),
    ("ix_games_visitor_team_id",      "games",            "visitor_team_id"),
    ("ix_bets_user_id",               "bets",             "user_id"),
    ("ix_bet_items_bet_id",           "bet_items",        "bet_id"),
    ("ix_bet_items_player_id",        "bet_items",        "player_id"),
]

with engine.connect() as conn:
    for idx_name, table, column in indexes:
        try:
            conn.execute(text(f"CREATE INDEX IF NOT EXISTS {idx_name} ON {table} ({column})"))
            print(f"  created: {idx_name}")
        except Exception as e:
            print(f"  skipped {idx_name}: {e}")
    conn.commit()

print("Done.")
