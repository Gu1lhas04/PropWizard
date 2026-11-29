from database import SessionLocal
from models import PlayerProp, Player

db = SessionLocal()
props = db.query(PlayerProp).all()
print(f"Total props: {len(props)}")

if len(props) > 0:
    print("Sample props:")
    for p in props[:10]:
        print(f"PlayerID: {p.player_id}, Name: {p.player_name}, Market: {p.market_key}, Desc: {p.description}, Point: {p.point}, Price: {p.price}")
else:
    print("No props found.")

# Check for a specific player if known, e.g. LeBron (2544) or whoever the user is looking at.
# I'll list players with props
players_with_props = db.query(PlayerProp.player_id).distinct().all()
print(f"Players with props IDs: {[p[0] for p in players_with_props]}")

db.close()
