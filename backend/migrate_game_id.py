from sqlalchemy import create_engine, text
from database import DATABASE_URL

engine = create_engine(DATABASE_URL)

def add_game_id():
    print("Adding game_id column...")
    with engine.begin() as conn:
        try:
            conn.execute(text("ALTER TABLE bet_items ADD COLUMN game_id VARCHAR"))
            print("Added column 'game_id'")
        except Exception as e:
            print(f"Column 'game_id' might already exist or error: {e}")
            
    print("Migration complete.")

if __name__ == "__main__":
    add_game_id()
