from sqlalchemy import create_engine, text, inspect
from database import DATABASE_URL
import sys

engine = create_engine(DATABASE_URL)

def fix_migration():
    print("Starting robust migration fix...")
    inspector = inspect(engine)
    columns = [c['name'] for c in inspector.get_columns('bet_items')]
    
    with engine.begin() as conn:
        if 'opponent_team_id' not in columns:
            print("Adding opponent_team_id...")
            conn.execute(text("ALTER TABLE bet_items ADD COLUMN opponent_team_id INTEGER"))
        else:
            print("opponent_team_id already exists.")

        if 'opponent_team_name' not in columns:
            print("Adding opponent_team_name...")
            conn.execute(text("ALTER TABLE bet_items ADD COLUMN opponent_team_name VARCHAR"))
        else:
            print("opponent_team_name already exists.")
            
        if 'game_id' not in columns:
            print("Adding game_id...")
            conn.execute(text("ALTER TABLE bet_items ADD COLUMN game_id VARCHAR"))
        else:
            print("game_id already exists.")

    print("Migration check/fix complete.")

if __name__ == "__main__":
    try:
        fix_migration()
    except Exception as e:
        print(f"Error during migration: {e}")
        sys.exit(1)
