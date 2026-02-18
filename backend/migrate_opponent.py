from sqlalchemy import create_engine, text
from database import DATABASE_URL

engine = create_engine(DATABASE_URL)

def add_columns():
    print("Adding opponent columns to bet_items...")
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE bet_items ADD COLUMN opponent_team_id INTEGER"))
            print("Added column 'opponent_team_id'")
        except Exception as e:
            print(f"Column 'opponent_team_id' likely exists: {e}")

        try:
            conn.execute(text("ALTER TABLE bet_items ADD COLUMN opponent_team_name VARCHAR"))
            print("Added column 'opponent_team_name'")
        except Exception as e:
            print(f"Column 'opponent_team_name' likely exists: {e}")
            
    print("Migration complete.")

if __name__ == "__main__":
    add_columns()
