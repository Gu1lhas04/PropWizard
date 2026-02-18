from sqlalchemy import create_engine, text
from database import DATABASE_URL
from sqlalchemy.exc import ProgrammingError

engine = create_engine(DATABASE_URL)

def add_column(conn, table, column, type):
    try:
        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {type}"))
        conn.commit()
        print(f"Added column '{column}'")
    except ProgrammingError as e:
        conn.rollback() # Rollback if column exists or other error
        if "already exists" in str(e):
             print(f"Column '{column}' already exists.")
        else:
             print(f"Error adding '{column}': {e}")
    except Exception as e:
        conn.rollback()
        print(f"Error adding '{column}': {e}")

with engine.connect() as conn:
    print("Migrating schema...")
    add_column(conn, "player_game_logs", "fga", "INTEGER")
    add_column(conn, "player_game_logs", "fg3a", "INTEGER")
    add_column(conn, "player_game_logs", "fgm", "INTEGER")
        
    print("Migration complete.")
