from services.season import current_season
from nba_api.stats.endpoints import leaguedashptstats

from cache import cache_get, cache_set
from clients.nba_proxy import nba_api_kwargs, reset_stats_session
import pandas as pd
import logging

logger = logging.getLogger(__name__)

TRACKING_TTL = 12 * 3600          # o worker atualiza a cada 4h
MEASURES = ("Passing", "Rebounding")


def _cache_key(measure_type: str) -> str:
    return f"nba:tracking:{measure_type}"


class TrackingStatsService:
    """Tracking stats da liga (LeagueDashPtStats).

    - refresh(): vai à NBA (stats.nba.com) — só no worker
    - get_player_tracking_stats(): lê do Redis — seguro na API
    """

    def refresh(self) -> None:
        for measure_type in MEASURES:
            try:
                dash = leaguedashptstats.LeagueDashPtStats(
                    pt_measure_type=measure_type,
                    season=current_season(),
                    season_type_all_star='Regular Season',
                    player_or_team='Player',
                    per_mode_simple='PerGame',
                    timeout=30,
                    **nba_api_kwargs(),
                )
                dfs = dash.get_data_frames()
                if dfs and not dfs[0].empty:
                    cache_set(_cache_key(measure_type), dfs[0].to_dict("records"), TRACKING_TTL)
            except Exception as e:
                logger.warning(f"Error fetching LeagueDashPtStats ({measure_type}): {e}")
                reset_stats_session()

    def _get_league_dash(self, measure_type: str):
        records = cache_get(_cache_key(measure_type))
        return pd.DataFrame(records) if records else None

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
