from services.season import current_season
import time
from nba_api.stats.endpoints import leaguedashptstats
import pandas as pd
import logging

logger = logging.getLogger(__name__)

# Cache de dados válidos: { measure_type: { 'timestamp': float, 'df': DataFrame } }
_CACHE = {}
CACHE_DURATION = 3600 * 4  # 4 horas

# Cache de falhas: { measure_type: float (timestamp) } — evita retry imediato
_FAIL_CACHE = {}
FAIL_RETRY_SECONDS = 15 * 60  # 15 minutos

class TrackingStatsService:
    def __init__(self):
        pass

    def _get_league_dash(self, measure_type: str):
        global _CACHE, _FAIL_CACHE
        now = time.time()

        # Devolver dados em cache válidos
        if measure_type in _CACHE:
            entry = _CACHE[measure_type]
            if now - entry['timestamp'] < CACHE_DURATION:
                return entry['df']

        # Se falhou recentemente, não tentar novamente
        if measure_type in _FAIL_CACHE:
            if now - _FAIL_CACHE[measure_type] < FAIL_RETRY_SECONDS:
                return None

        try:
            dash = leaguedashptstats.LeagueDashPtStats(
                pt_measure_type=measure_type,
                season=current_season(),
                season_type_all_star='Regular Season',
                player_or_team='Player',
                per_mode_simple='PerGame',
                timeout=8,
            )
            dfs = dash.get_data_frames()
            if dfs:
                df = dfs[0]
                _CACHE[measure_type] = {'timestamp': now, 'df': df}
                _FAIL_CACHE.pop(measure_type, None)
                return df
        except Exception as e:
            logger.warning(f"Error fetching LeagueDashPtStats ({measure_type}): {e}")
            _FAIL_CACHE[measure_type] = now
            return None
        return None

    def get_player_tracking_stats(self, player_id: int):
        stats = {}
        
        # 1. Potential Assists (Passing)
        df_pass = self._get_league_dash('Passing')
        if df_pass is not None and not df_pass.empty:
            row = df_pass[df_pass['PLAYER_ID'] == player_id]
            if not row.empty:
                stats['potential_ast'] = float(row.iloc[0]['POTENTIAL_AST'])
                stats['ast'] = float(row.iloc[0]['AST'])
                stats['ast_conversion_rate'] = float(row.iloc[0]['AST_TO_PASS_PCT']) if 'AST_TO_PASS_PCT' in row else 0

        # 2. Rebound Chances (Rebounding)
        df_reb = self._get_league_dash('Rebounding')
        if df_reb is not None and not df_reb.empty:
            row = df_reb[df_reb['PLAYER_ID'] == player_id]
            if not row.empty:
                stats['reb_chances'] = float(row.iloc[0]['REB_CHANCES'])
                stats['reb'] = float(row.iloc[0]['REB'])
                stats['reb_conversion_rate'] = float(row.iloc[0]['REB_CHANCE_PCT']) if 'REB_CHANCE_PCT' in row else 0
                stats['adj_reb_chance_pct'] = float(row.iloc[0]['REB_CHANCE_PCT_ADJ']) if 'REB_CHANCE_PCT_ADJ' in row else 0

        # 3. Catch & Shoot (Shooting) - optional, for 3PM hints
        # df_shoot = self._get_league_dash('CatchShoot')
        # if df_shoot is not None:
        #     # ... extract c&s 3pa ...
        #     pass

        return stats
