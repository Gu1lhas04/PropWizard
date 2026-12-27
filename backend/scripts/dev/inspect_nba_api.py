import inspect

from nba_api.live.nba import endpoints as live_endpoints
from nba_api.stats import endpoints as stats_endpoints

print("=== LIVE ENDPOINTS ===")
for name, obj in inspect.getmembers(live_endpoints):
    if inspect.isclass(obj):
        print(name)

print("\n=== STATS ENDPOINTS (Shot Chart related) ===")
for name, obj in inspect.getmembers(stats_endpoints):
    if inspect.isclass(obj) and "shot" in name.lower():
        print(name)

print("\n=== STATS ENDPOINTS (Boxscore related) ===")
for name, obj in inspect.getmembers(stats_endpoints):
    if inspect.isclass(obj) and "boxscore" in name.lower():
        print(name)
