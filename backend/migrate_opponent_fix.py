from sqlalchemy import create_engine, text
from database import DATABASE_URL

engine = create_engine(DATABASE_URL)

def add_columns():
    print("Fixing opponent columns in bet_items...")
    # Use engine.begin() to automatically commit the transaction
    with engine.begin() as conn:
        try:
            conn.execute(text("ALTER TABLE bet_items ADD COLUMN opponent_team_id INTEGER"))
            print("Added column 'opponent_team_id'")
        except Exception as e:
            # PostgreSQL error code for DuplicateColumn is 42701, but sqlalchemy wraps it.
            # We'll just catch general exception and print it.
            print(f"Column 'opponent_team_id' might already exist or error: {e}")

        try:
            conn.execute(text("ALTER TABLE bet_items ADD COLUMN opponent_team_name VARCHAR"))
            print("Added column 'opponent_team_name'")
        except Exception as e:
            print(f"Column 'opponent_team_name' might already exist or error: {e}")
            
    print("Migration fix complete.")

if __name__ == "__main__":
    add_columns()
