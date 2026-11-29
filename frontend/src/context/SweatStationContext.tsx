import { API_URL } from "../lib/api";
import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import { useNotifications } from "./NotificationContext";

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

interface BetHistoryItem {
  player_id: number;
  player_name: string;
  player_image: string | null;
  team_abbr: string;
  team_image: string | null;
  opponent: string;
  opponent_image: string | null;
  stat_key: string;
  stat: string;
  line: number;
  selection: string;
  odds: number;
  game_id: string | null;
  game_date: string | null;
  result: string | null;
}

interface BetHistory {
  id: number;
  status: string;
  wager: number;
  odds: number;
  payout: number;
  items: BetHistoryItem[];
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

const API_BASE = API_URL;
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


export function SweatStationProvider({ children }: { children: ReactNode }) {
  const [activeBets, setActiveBets] = useState<SweatBet[]>([]);
  const [isSweatOpen, setSweatOpen] = useState(false);
  const [hasLiveGames, setHasLiveGames] = useState(false);
  const pendingBetsRef = useRef<BetHistory[]>([]);
  const liveIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  // Tracks previous live state per prop: key = `${betId}_${playerId}_${statKey}`
  const prevLiveRef = useRef<Record<string, { value: number; gameStatus: number; result: string | null }>>({});
  const { addNotification } = useNotifications();


  const toggleSweat = useCallback(() => setSweatOpen((p) => !p), []);

  const totalPropCount = activeBets.reduce((sum, b) => sum + b.items.length, 0);

  // ── Fetch pending bets from history ────────────────────────────────
  const fetchPendingBets = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/bets/history`, { credentials: "include" });
      if (!res.ok) return;
      const data: BetHistory[] = await res.json();
      const pending = data.filter((b) => b.status === "PENDING");
      pendingBetsRef.current = pending;

      if (pending.length === 0) {
        setActiveBets([]);
        return;
      }

      setActiveBets((prev) => {
        return pending.map((bet) => {
          const existingBet = prev.find((b) => b.betId === bet.id);

          const items: SweatBetProp[] = bet.items.map((item) => {
            // Preserve live data if already exists
            const existingItem = existingBet?.items.find(
              (p) => p.playerId === item.player_id && p.statKey === item.stat_key
            );
            if (existingItem) return existingItem;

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
              currentValue: 0,
              progress: 0,
              onPace: false,
              projectedValue: 0,
              gameStatus: 1,
              period: 0,
              clock: "",
              result: item.result,
            };
          });

          return {
            betId: bet.id,
            wager: bet.wager,
            totalOdds: bet.odds,
            payout: bet.payout,
            status: bet.status,
            items,
          };
        });
      });
    } catch {
      // silent
    }
  }, []);

  // ── Fetch live stats ──────────────────────────────────────────────
  const fetchLiveStats = useCallback(async () => {
    const pending = pendingBetsRef.current;
    if (pending.length === 0) return;

    const playerIds = new Set<number>();
    const gameIds = new Set<string>();

    for (const bet of pending) {
      for (const item of bet.items) {
        if (item.game_id) {
          playerIds.add(item.player_id);
          gameIds.add(item.game_id);
        }
      }
    }

    if (playerIds.size === 0 || gameIds.size === 0) return;

    try {
      const params = new URLSearchParams({
        player_ids: Array.from(playerIds).join(","),
        game_ids: Array.from(gameIds).join(","),
      });
      const res = await fetch(`${API_BASE}/bets/live-stats?${params}`);
      if (!res.ok) return;
      const liveData: Record<string, any> = await res.json();

      let anyLive = false;
      let anyNewlyFinished = false;

      // ── Pass 1: compute notifications using pendingBetsRef (always current) ──
      // Uses raw BetHistory items which have player info for notification display.
      const notifsToSend: import("./NotificationContext").LiveNotification[] = [];

      for (const bet of pendingBetsRef.current) {
        for (const item of bet.items) {
          const stats = liveData[String(item.player_id)];
          if (!stats) continue;

          const gameStatus: number = stats.game_status ?? 1;
          const liveKey = STAT_KEY_MAP[item.stat_key];
          const currentValue: number = liveKey ? (stats[liveKey] ?? 0) : 0;
          const minutesPlayed: number = stats.minutes_played ?? 0;
          const progress = item.line > 0 ? currentValue / item.line : 0;

          if (gameStatus === 2) anyLive = true;

          let result: string | null = item.result ?? null;
          if (gameStatus === 3 && !result) {
            if (minutesPlayed === 0) {
              result = "VOID";
            } else {
              anyNewlyFinished = true;
              result = item.selection === "OVER"
                ? (currentValue > item.line ? "WON" : "LOST")
                : (currentValue < item.line ? "WON" : "LOST");
            }
          }

          const prevKey = `${bet.id}_${item.player_id}_${item.stat_key}`;
          const prev = prevLiveRef.current[prevKey];

          if (prev) {
            const base: import("./NotificationContext").LiveNotification = {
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
              notifsToSend.push({ ...base, currentValue: 0, progress: 0, hitLine: false });
            }
            if (gameStatus === 2 && currentValue > prev.value) {
              notifsToSend.push(base);
            }
            if (!prev.result && (result === "WON" || result === "LOST")) {
              notifsToSend.push({ ...base, hitLine: result === "WON" });
            }
          }

          prevLiveRef.current[prevKey] = { value: currentValue, gameStatus, result };
        }
      }

      // ── Pass 2: update activeBets state with functional updater ──────────────
      setActiveBets((prev) =>
        prev.map((bet) => ({
          ...bet,
          items: bet.items.map((prop) => {
            const stats = liveData[String(prop.playerId)];
            if (!stats) return prop;

            const gameStatus: number = stats.game_status ?? prop.gameStatus;
            const period: number = stats.period ?? 0;
            const clock: string = stats.clock ?? "";
            const liveKey = STAT_KEY_MAP[prop.statKey];
            const currentValue: number = liveKey ? (stats[liveKey] ?? 0) : 0;
            const progress = prop.line > 0 ? currentValue / prop.line : 0;

            let projectedValue = 0;
            let onPace = false;
            if (gameStatus === 2 && period > 0) {
              projectedValue = calculateProjection(currentValue, period, clock);
              onPace = prop.selection === "OVER"
                ? projectedValue >= prop.line
                : projectedValue <= prop.line;
            }

            // Use result already computed and stored in prevLiveRef in pass 1
            const prevKey = `${bet.betId}_${prop.playerId}_${prop.statKey}`;
            const result = prevLiveRef.current[prevKey]?.result ?? prop.result;

            return { ...prop, currentValue, progress, onPace, projectedValue, gameStatus, period, clock, result };
          }),
        }))
      );

      notifsToSend.forEach(addNotification);
      setHasLiveGames(anyLive);

      if (anyNewlyFinished) {
        fetch(`${API_BASE}/bets/grade`, { method: "POST" })
          .then(() => {
            fetchPendingBets();
            window.dispatchEvent(new CustomEvent("bets-graded"));
          })
          .catch(() => {/* silent */});
      }
    } catch {
      // silent
    }
  }, [fetchPendingBets]);

  // ── Polling lifecycle ─────────────────────────────────────────────
  useEffect(() => {
    fetchPendingBets();
    const historyInterval = setInterval(fetchPendingBets, HISTORY_POLL_MS);
    return () => clearInterval(historyInterval);
  }, [fetchPendingBets]);

  useEffect(() => {
    const startLivePolling = async () => {
      await fetchPendingBets();
      if (pendingBetsRef.current.length > 0) {
        fetchLiveStats();
        liveIntervalRef.current = setInterval(fetchLiveStats, LIVE_POLL_MS);
      }
    };

    startLivePolling();

    const recheckInterval = setInterval(async () => {
      await fetchPendingBets();
      const hasBets = pendingBetsRef.current.length > 0;

      if (hasBets && !liveIntervalRef.current) {
        fetchLiveStats();
        liveIntervalRef.current = setInterval(fetchLiveStats, LIVE_POLL_MS);
      } else if (!hasBets && liveIntervalRef.current) {
        clearInterval(liveIntervalRef.current);
        liveIntervalRef.current = null;
      }
    }, HISTORY_POLL_MS);

    return () => {
      clearInterval(recheckInterval);
      if (liveIntervalRef.current) clearInterval(liveIntervalRef.current);
    };
  }, [fetchPendingBets, fetchLiveStats]);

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
