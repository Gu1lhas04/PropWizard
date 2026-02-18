"""Add 'min' column to player_game_logs table."""
from database import engine
from sqlalchemy import text

with engine.connect() as conn:
    try:
        conn.execute(text("ALTER TABLE player_game_logs ADD COLUMN min FLOAT"))
        conn.commit()
        print("Column 'min' added to player_game_logs.")
    except Exception as e:
        if "duplicate column" in str(e).lower():
            print("Column 'min' already exists, skipping.")
        else:
            raise e
