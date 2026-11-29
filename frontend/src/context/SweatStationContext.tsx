import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import { useNotifications, type LiveNotification } from "./NotificationContext";
import { useBetHistory, useGradeBets, useLiveStats } from "../api/bets";
import { useMe } from "../api/session";
import type { BetHistoryItem, LivePlayerStats } from "../api/types";

// ── Types ────────────────────────────────────────────────────────────────

export interface SweatBetProp {
  playerId: number;
  playerName: string;
  playerImage: string | null;
  teamAbbr: string;
  teamImage: string | null;
  opponent: string;
  opponentImage: string | null;
  statKey: string;
  statLabel: string;
  line: number;
  selection: string; // OVER / UNDER
  odds: number;
  gameId: string | null;
  gameDate: string | null;
  // Live data
  currentValue: number;
  progress: number; // ratio currentValue / line
  onPace: boolean;
  projectedValue: number;
  gameStatus: number; // 1=scheduled, 2=live, 3=final
  period: number;
  clock: string;
  result: string | null; // WON / LOST / null
}

export interface SweatBet {
  betId: number;
  wager: number;
  totalOdds: number;
  payout: number;
  status: string;
  items: SweatBetProp[];
}



const STAT_KEY_MAP: Record<string, string> = {
  player_points: "pts",
  player_rebounds: "reb",
  player_assists: "ast",
  player_threes: "fg3m",
  player_blocks: "blk",
  player_steals: "stl",
  player_points_rebounds_assists: "pts_ast_reb",
  player_points_assists: "pts_ast",
  player_points_rebounds: "pts_reb",
  player_rebounds_assists: "ast_reb",
};

interface SweatStationContextValue {
  activeBets: SweatBet[];
  isSweatOpen: boolean;
  toggleSweat: () => void;
  setSweatOpen: (open: boolean) => void;
  hasLiveGames: boolean;
  totalPropCount: number;
}

const SweatStationContext = createContext<SweatStationContextValue | null>(null);

const HISTORY_POLL_MS = 30_000;
const LIVE_POLL_MS = 12_000;

const TOTAL_GAME_MINUTES = 48;

function parseClockSeconds(clock: string): number {
  const match = clock.match(/PT(\d+)M([\d.]+)S/);
  if (!match) return 0;
  return parseInt(match[1]) * 60 + parseFloat(match[2]);
}

function getElapsedMinutes(period: number, clock: string): number {
  const periodMinutes = 12;
  const completedPeriods = Math.max(0, period - 1);
  const clockSeconds = parseClockSeconds(clock);
  const elapsedInPeriod = periodMinutes * 60 - clockSeconds;
  return (completedPeriods * periodMinutes * 60 + elapsedInPeriod) / 60;
}

function calculateProjection(currentValue: number, period: number, clock: string): number {
  const elapsed = getElapsedMinutes(period, clock);
  if (elapsed <= 0) return 0;
  const rate = currentValue / elapsed;
  return Math.round(rate * TOTAL_GAME_MINUTES * 10) / 10;
}


function decideResult(item: BetHistoryItem, stats: LivePlayerStats | undefined): string | null {
  if (item.result) return item.result;
  if (!stats || stats.game_status !== 3) return null;
  const liveKey = STAT_KEY_MAP[item.stat_key];
  const value = liveKey ? Number(stats[liveKey] ?? 0) : 0;
  if ((stats.minutes_played ?? 0) === 0) return "VOID";
  return item.selection === "OVER"
    ? (value > item.line ? "WON" : "LOST")
    : (value < item.line ? "WON" : "LOST");
}

export function SweatStationProvider({ children }: { children: ReactNode }) {
  const [isSweatOpen, setSweatOpen] = useState(false);
  const { addNotification } = useNotifications();
  const toggleSweat = useCallback(() => setSweatOpen((p) => !p), []);

  // ── Apostas pendentes (polling 30s) ───────────────────────────────
  const { data: me } = useMe();
  const { data: history } = useBetHistory({ enabled: !!me, refetchInterval: HISTORY_POLL_MS });
  const pending = useMemo(() => (history ?? []).filter((b) => b.status === "PENDING"), [history]);

  // ── Stats ao vivo dos jogadores dessas apostas (polling 12s) ──────
  const { playerIds, gameIds } = useMemo(() => {
    const players = new Set<number>();
    const games = new Set<string>();
    for (const bet of pending) {
      for (const item of bet.items) {
        if (item.game_id) {
          players.add(item.player_id);
          games.add(item.game_id);
        }
      }
    }
    return {
      playerIds: [...players].sort((a, b) => a - b),
      gameIds: [...games].sort(),
    };
  }, [pending]);
  const { data: liveData, dataUpdatedAt } = useLiveStats(playerIds, gameIds, LIVE_POLL_MS);

  // ── Estado de cada aposta: função dos dados mais recentes ─────────
  const activeBets: SweatBet[] = useMemo(() => pending.map((bet) => ({
    betId: bet.id,
    wager: bet.wager,
    totalOdds: bet.odds,
    payout: bet.payout,
    status: bet.status,
    items: bet.items.map((item): SweatBetProp => {
      const stats = liveData?.[String(item.player_id)];
      const gameStatus = stats?.game_status ?? 1;
      const period = stats?.period ?? 0;
      const clock = stats?.clock ?? "";
      const liveKey = STAT_KEY_MAP[item.stat_key];
      const currentValue = stats && liveKey ? Number(stats[liveKey] ?? 0) : 0;
      const progress = item.line > 0 ? currentValue / item.line : 0;

      let projectedValue = 0;
      let onPace = false;
      if (gameStatus === 2 && period > 0) {
        projectedValue = calculateProjection(currentValue, period, clock);
        onPace = item.selection === "OVER" ? projectedValue >= item.line : projectedValue <= item.line;
      }

      return {
        playerId: item.player_id,
        playerName: item.player_name,
        playerImage: item.player_image,
        teamAbbr: item.team_abbr,
        teamImage: item.team_image,
        opponent: item.opponent || "N/A",
        opponentImage: item.opponent_image,
        statKey: item.stat_key,
        statLabel: item.stat,
        line: item.line,
        selection: item.selection,
        odds: item.odds,
        gameId: item.game_id,
        gameDate: item.game_date,
        currentValue,
        progress,
        onPace,
        projectedValue,
        gameStatus,
        period,
        clock,
        result: decideResult(item, stats),
      };
    }),
  })), [pending, liveData]);

  const hasLiveGames = !!liveData && Object.values(liveData).some((s) => s.game_status === 2);
  const totalPropCount = activeBets.reduce((sum, b) => sum + b.items.length, 0);

  // ── Efeitos: notificações e avaliação quando um jogo acaba ────────
  // Estado anterior por prop: key = `${betId}_${playerId}_${statKey}`
  const prevLiveRef = useRef<Record<string, { value: number; gameStatus: number; result: string | null }>>({});
  const gradeRequestedRef = useRef<Set<string>>(new Set());
  const { mutate: gradeBets } = useGradeBets();

  useEffect(() => {
    if (!liveData) return;
    let anyNewlyFinished = false;

    for (const bet of pending) {
      for (const item of bet.items) {
        const stats = liveData[String(item.player_id)];
        if (!stats) continue;

        const gameStatus = stats.game_status ?? 1;
        const liveKey = STAT_KEY_MAP[item.stat_key];
        const currentValue = liveKey ? Number(stats[liveKey] ?? 0) : 0;
        const progress = item.line > 0 ? currentValue / item.line : 0;
        const result = decideResult(item, stats);
        const key = `${bet.id}_${item.player_id}_${item.stat_key}`;

        if (!item.result && (result === "WON" || result === "LOST") && !gradeRequestedRef.current.has(key)) {
          gradeRequestedRef.current.add(key);
          anyNewlyFinished = true;
        }

        const prev = prevLiveRef.current[key];
        if (prev) {
          const base: LiveNotification = {
            id: `sweat-${bet.id}-${item.player_id}-${item.stat_key}-${Date.now()}`,
            playerName: item.player_name,
            playerImage: item.player_image,
            teamAbbr: item.team_abbr,
            statLabel: item.stat,
            statKey: item.stat_key,
            currentValue,
            line: item.line,
            selection: item.selection,
            odds: item.odds,
            progress,
            hitLine: item.selection === "OVER" ? currentValue > item.line : currentValue < item.line,
            timestamp: Date.now(),
          };
          if (prev.gameStatus === 1 && gameStatus === 2) {
            addNotification({ ...base, currentValue: 0, progress: 0, hitLine: false });
          }
          if (gameStatus === 2 && currentValue > prev.value) {
            addNotification(base);
          }
          if (!prev.result && (result === "WON" || result === "LOST")) {
            addNotification({ ...base, hitLine: result === "WON" });
          }
        }
        prevLiveRef.current[key] = { value: currentValue, gameStatus, result };
      }
    }

    if (anyNewlyFinished) {
      gradeBets(undefined, {
        onSuccess: () => window.dispatchEvent(new CustomEvent("bets-graded")),
      });
    }
    // corre a cada novo resultado do polling ao vivo
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataUpdatedAt]);

  return (
    <SweatStationContext.Provider
      value={{ activeBets, isSweatOpen, toggleSweat, setSweatOpen, hasLiveGames, totalPropCount }}
    >
      {children}
    </SweatStationContext.Provider>
  );
}

export function useSweatStation(): SweatStationContextValue {
  const ctx = useContext(SweatStationContext);
  if (!ctx)
    throw new Error("useSweatStation must be used within SweatStationProvider");
  return ctx;
}
