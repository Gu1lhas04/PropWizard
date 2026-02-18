from sqlalchemy import create_engine
from database import DATABASE_URL, Base
from models import Wallet, Bet, BetItem

engine = create_engine(DATABASE_URL)

def create_tables():
    print("Creating wallet and bet tables...")
    try:
        Wallet.__table__.create(engine)
        print("Created table 'wallets'")
    except Exception as e:
        print(f"Error creating 'wallets': {e}")

    try:
        Bet.__table__.create(engine)
        print("Created table 'bets'")
    except Exception as e:
        print(f"Error creating 'bets': {e}")

    try:
        BetItem.__table__.create(engine)
        print("Created table 'bet_items'")
    except Exception as e:
        print(f"Error creating 'bet_items': {e}")
    
    print("Migration complete.")

if __name__ == "__main__":
    create_tables()
