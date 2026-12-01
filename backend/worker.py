"""Worker: corre as tarefas agendadas fora da API.

Ã‰ o Ãºnico processo que vai buscar dados Ã  NBA e aos sites de props de forma
periÃ³dica. A API sÃ³ lÃª da BD e do Redis.

Uso: python worker.py
"""
import logging
import signal
import time
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

import config  # carrega o .env
import jobs
from cache import cache_set, release_lock, run_once_per, try_lock
from logging_setup import setup_logging

setup_logging()
logger = logging.getLogger("worker")


# --- tarefas -----------------------------------------------------------------

def refresh_live_games() -> None:
    """MantÃ©m quentes no Redis o placar e os jogos a decorrer."""
    from clients import nba_live

    board = nba_live.refresh_scoreboard()
    for game in board.get("scoreboard", {}).get("games", []):
        game_id = game.get("gameId")
        status = game.get("gameStatus")
        # jogos a decorrer: sempre; terminados: uma Ãºltima vez (ficam em cache 6h)
        if status == 2 or (status == 3 and run_once_per(f"final_warm:{game_id}", 6 * 3600)):
            try:
                nba_live.refresh_game(game_id)
            except Exception:
                logger.warning("Falha a atualizar o jogo %s", game_id, exc_info=True)


def grade_bets() -> None:
    from models import Bet
    from services.bet_grading import run_grading_job
    from services.telegram_alerts import notify_graded_bets

    from services.picks import grade_picks

    pending = _with_db(lambda db: [b.id for b in db.query(Bet.id).filter(Bet.status == "PENDING")])
    run_grading_job()
    n = _with_db(grade_picks)
    if n:
        logger.info("Historial: %d recomendação(ões) corrigida(s)", n)
    if pending:
        sent = _with_db(lambda db: notify_graded_bets(db, pending))
        if sent:
            logger.info("Telegram: %d aviso(s) de apostas corrigidas", sent)


def refresh_gamelogs() -> None:
    from services.nba_stats import run_gamelog_refresh_job
    run_gamelog_refresh_job()


def update_scores() -> None:
    from services.nba_schedule import run_scores_update_job
    run_scores_update_job()


def update_schedule() -> None:
    from services.nba_schedule import run_schedule_update_job
    run_schedule_update_job()


def refresh_props() -> None:
    from services.history_tracking import record_prop_lines
    if config.PT_ODDS_URL:
        # Linhas das casas de apostas (Leon, 22Bet, ...) via pt-odds-api
        from services.bookmaker_props import run_bookmaker_props_job
        _with_db(run_bookmaker_props_job)
    elif run_once_per("covers_props", 30 * 60):
        # scraper antigo do covers.com: pesado (um Chromium por jogo), no máximo de 30 em 30 min
        from scripts.fetch_props import run_props_scrape_job
        run_props_scrape_job()
    n = _with_db(record_prop_lines)
    logger.info("Histórico de linhas: %d prop(s) mudaram", n)


def track_injuries() -> None:
    """Lê os lineups da Rotowire e grava mudanças de estado (ex: questionable -> out)."""
    from sqlalchemy import func

    from models import PlayerStatusHistory
    from services.history_tracking import record_player_statuses
    from services.lineups_scraper import scrape_nba_lineups
    from services.history_tracking import nba_today
    from services.telegram_alerts import notify_confirmed_lineups, notify_status_changes

    lineups = scrape_nba_lineups(force=True)
    last_id = _with_db(lambda db: db.query(func.max(PlayerStatusHistory.id)).scalar() or 0)
    n = _with_db(lambda db: record_player_statuses(db, lineups))
    if n:
        logger.info("Histórico de estados: %d mudança(s)", n)
        sent = _with_db(lambda db: notify_status_changes(db, last_id))
        if sent:
            logger.info("Telegram: %d aviso(s) de lesões", sent)
    sent = _with_db(lambda db: notify_confirmed_lineups(db, lineups, nba_today()))
    if sent:
        logger.info("Telegram: %d aviso(s) de cinco inicial confirmado", sent)


def snapshot_picks() -> None:
    """Guarda as props recomendadas (>= 80%) dos jogos que ainda não começaram."""
    from services.picks import snapshot_picks as snapshot
    n = _with_db(snapshot)
    if n:
        logger.info("Historial: %d recomendação(ões) nova(s)", n)


def telegram_updates() -> None:
    """Mensagens enviadas ao bot (/start <código> liga a conta, /parar desliga)."""
    from services.telegram_alerts import process_updates
    _with_db(process_updates)


BACKFILL_PLAYERS_PER_RUN = 100


def backfill_player_gamelogs() -> None:
    """Completa a Ã©poca dos jogadores que sÃ³ tÃªm alguns jogos (vindos do resumo diÃ¡rio),
    comeÃ§ando pelos que tÃªm menos. Assim o grÃ¡fico jÃ¡ estÃ¡ completo quando alguÃ©m o abre."""
    from sqlalchemy import func

    from cache import cache_get
    from database import SessionLocal
    from models import Player, PlayerGameLog
    from services.nba_stats import NBAStatsService

    db = SessionLocal()
    try:
        counts = (
            db.query(Player.id, func.count(PlayerGameLog.id))
            .outerjoin(PlayerGameLog, PlayerGameLog.player_id == Player.id)
            .filter(Player.team_id.isnot(None))
            .group_by(Player.id)
            .order_by(func.count(PlayerGameLog.id).asc(), Player.id.asc())
            .all()
        )
        todo = [pid for pid, _ in counts if not cache_get(f"backfilled:{pid}")][:BACKFILL_PLAYERS_PER_RUN]
        service = NBAStatsService(db)
        done = 0
        for pid in todo:
            if service.update_player_gamelog(pid, force=True):
                cache_set(f"backfilled:{pid}", 1, 24 * 3600)
                done += 1
        logger.info("Backfill de gamelogs: %d/%d jogadores atualizados", done, len(todo))
    finally:
        db.close()


def refresh_tracking() -> None:
    from services.tracking_stats import TrackingStatsService
    TrackingStatsService().refresh()


# --- pedidos da API (fila no Redis) -------------------------------------------

def _with_db(fn):
    from database import SessionLocal
    db = SessionLocal()
    try:
        return fn(db)
    finally:
        db.close()


GAMELOG_ATTEMPTS = 3


def _handle_player_gamelog(player_id: int) -> None:
    """Gamelogs de um jogador; o stats.nba.com falha de forma intermitente â†’ atÃ© 3 tentativas."""
    from services.nba_stats import NBAStatsService
    for attempt in range(GAMELOG_ATTEMPTS):
        ok = _with_db(lambda db: NBAStatsService(db).update_player_gamelog(int(player_id), force=attempt > 0))
        if ok:
            return
        if attempt < GAMELOG_ATTEMPTS - 1:
            time.sleep(2 * (attempt + 1))
    logger.warning("Gamelogs do jogador %s: falhou %d vezes", player_id, GAMELOG_ATTEMPTS)


def _handle_shot_zones(player_id: int) -> None:
    from services.shot_zones import refresh_player_zones
    refresh_player_zones(int(player_id))


def _handle_def_zones(nba_team_id: int, team_name: str) -> None:
    from services.shot_zones import refresh_team_def_zones
    refresh_team_def_zones(int(nba_team_id), team_name)


def _handle_scores_for_date(date: str) -> None:
    from datetime import date as date_cls
    from services.game_scores import update_scores_for_date
    _with_db(lambda db: update_scores_for_date(db, date_cls.fromisoformat(date)))


def _handle_schedule_upcoming() -> None:
    from services.nba_schedule import NBAScheduleService
    _with_db(lambda db: NBAScheduleService(db).update_upcoming_games(days=7))


def _handle_pbp_v2(game_id: str) -> None:
    from clients import nba_live
    nba_live.refresh_playbyplay_v2(game_id)


REQUEST_HANDLERS = {
    "player_gamelog": _handle_player_gamelog,
    "shot_zones": _handle_shot_zones,
    "def_zones": _handle_def_zones,
    "scores_for_date": _handle_scores_for_date,
    "schedule_upcoming": _handle_schedule_upcoming,
    "pbp_v2": _handle_pbp_v2,
}


def process_nba_requests(max_items: int = 5) -> int:
    """Processa os pedidos da API Ã  NBA. Devolve quantos tratou."""
    import nba_requests
    done = 0
    for item in nba_requests.pop(max_items):
        handler = REQUEST_HANDLERS.get(item.get("kind"))
        if handler is None:
            logger.warning("Pedido desconhecido na fila: %s", item)
            continue
        try:
            handler(**item.get("params", {}))
            done += 1
        except Exception:
            logger.warning("Pedido %s falhou", item, exc_info=True)
            from clients.nba_proxy import reset_stats_session
            reset_stats_session()
    return done


# id -> (funÃ§Ã£o, intervalo em segundos, correr logo ao arrancar, lock em segundos)
JOBS = {
    "refresh_live":     (refresh_live_games, 10,        True,  60),
    "grade_bets":       (grade_bets,         5 * 60,    False, 15 * 60),
    "refresh_gamelogs": (refresh_gamelogs,   60 * 60,   True,  50 * 60),
    "update_scores":    (update_scores,      60 * 60,   True,  50 * 60),
    "update_schedule":  (update_schedule,    6 * 3600,  True,  60 * 60),
    "refresh_props":    (refresh_props,      10 * 60,   False, 9 * 60),
    "nba_requests":     (process_nba_requests, 3,       True,  5 * 60),
    "refresh_tracking": (refresh_tracking,   4 * 3600,  True,  30 * 60),
    "track_injuries":   (track_injuries,     5 * 60,    True,  4 * 60),
    "backfill_gamelogs": (backfill_player_gamelogs, 15 * 60, True, 14 * 60),
    "telegram_updates": (telegram_updates,   5,         True,  60),
    "snapshot_picks":   (snapshot_picks,     30 * 60,   True,  10 * 60),
}
assert set(JOBS) == set(jobs.JOB_IDS)


# Locks de tarefas que este processo tem neste momento (libertados ao parar)
_held_locks: set[str] = set()


def release_held_locks() -> None:
    """Liberta os locks deste processo. Chamado ao parar o worker: sem isto, um
    restart a meio de uma tarefa deixava o lock preso atÃ© expirar (atÃ© 1h) e a
    tarefa (ex: a fila de pedidos Ã  NBA) ficava parada esse tempo todo."""
    for key in list(_held_locks):
        release_lock(key)
        _held_locks.discard(key)


def run_job(job_id: str) -> None:
    """Corre uma tarefa com lock no Redis (nunca duas cÃ³pias ao mesmo tempo,
    mesmo com vÃ¡rios workers) e regista o resultado para o /admin/jobs."""
    fn, _, _, lock_ttl = JOBS[job_id]
    lock_key = f"job:{job_id}"
    if not try_lock(lock_key, lock_ttl):
        logger.info("%s jÃ¡ estÃ¡ a correr noutro processo â€” a saltar", job_id)
        return
    _held_locks.add(lock_key)
    start = time.monotonic()
    try:
        fn()
        jobs.record_run(job_id, "ok", time.monotonic() - start)
    except Exception as e:
        logger.exception("Tarefa %s falhou", job_id)
        jobs.record_run(job_id, "error", time.monotonic() - start, error=str(e)[:500])
    finally:
        release_lock(lock_key)
        _held_locks.discard(lock_key)


def build_scheduler() -> BlockingScheduler:
    scheduler = BlockingScheduler(timezone=timezone.utc)
    now = datetime.now(timezone.utc)
    for job_id, (_, seconds, run_now, _) in JOBS.items():
        # atenÃ§Ã£o: next_run_time=None deixaria a tarefa em pausa â€” sÃ³ passar se for para correr jÃ¡
        extra = {"next_run_time": now} if run_now else {}
        scheduler.add_job(
            run_job, "interval", seconds=seconds, args=[job_id], id=job_id,
            max_instances=1, coalesce=True, misfire_grace_time=seconds, **extra,
        )

    def housekeeping() -> None:
        # pedidos da API (/admin/...) para correr uma tarefa jÃ¡
        for job_id in JOBS:
            if jobs.pop_trigger(job_id):
                logger.info("Pedido para correr %s agora", job_id)
                scheduler.modify_job(job_id, next_run_time=datetime.now(timezone.utc))
        next_runs = {
            j.id: j.next_run_time.isoformat() if j.next_run_time else None
            for j in scheduler.get_jobs() if j.id in JOBS
        }
        jobs.record_heartbeat(next_runs)

    scheduler.add_job(housekeeping, "interval", seconds=5, id="housekeeping",
                      next_run_time=now, max_instances=1, coalesce=True)
    return scheduler


def main() -> None:
    scheduler = build_scheduler()

    def _stop(signum, frame):
        logger.info("A parar o worker (sinal %s)", signum)
        release_held_locks()
        scheduler.shutdown(wait=False)

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    logger.info("Worker a arrancar com %d tarefas: %s", len(JOBS), ", ".join(JOBS))
    scheduler.start()


if __name__ == "__main__":
    main()
