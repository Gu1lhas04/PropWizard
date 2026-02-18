import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  useCallback,
  type ReactNode,
} from "react";

// ── Types ────────────────────────────────────────────────────────────────

export interface LiveNotification {
  id: string;
  playerName: string;
  playerImage: string | null;
  teamAbbr: string;
  statLabel: string;
  statKey: string;
  currentValue: number;
  line: number;
  selection: string; // OVER / UNDER
  odds: number;
  progress: number; // 0-1 ratio currentValue/line
  hitLine: boolean;
  timestamp: number;
}

interface BetHistoryItem {
  player_id: number;
  player_name: string;
  player_image: string | null;
  team_abbr: string;
  stat_key: string;
  stat: string;
  line: number;
  selection: string;
  odds: number;
  game_id: string | null;
}

interface BetHistory {
  id: number;
  status: string;
  items: BetHistoryItem[];
}

// Map market_key -> live stat key used by /bets/live-stats response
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

interface NotificationContextValue {
  notifications: LiveNotification[];
  dismissNotification: (id: string) => void;
}

const NotificationContext = createContext<NotificationContextValue | null>(null);

const API_BASE = "http://localhost:8082";
const HISTORY_POLL_MS = 60_000;
const LIVE_POLL_MS = 12_000;
const MAX_NOTIFICATIONS = 3;
const NOTIFICATION_TTL_MS = 6_000;

export function NotificationProvider({ children }: { children: ReactNode }) {
  const [notifications, setNotifications] = useState<LiveNotification[]>([]);
  const prevStatsRef = useRef<Record<string, Record<string, number>>>({});
  const pendingBetsRef = useRef<BetHistory[]>([]);
  const liveIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const historyIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const initialPollDone = useRef(false);

  // Auto-dismiss notifications after TTL
  useEffect(() => {
    if (notifications.length === 0) return;
    const timer = setInterval(() => {
      const now = Date.now();
      setNotifications((prev) =>
        prev.filter((n) => now - n.timestamp < NOTIFICATION_TTL_MS)
      );
    }, 1000);
    return () => clearInterval(timer);
  }, [notifications.length]);

  const dismissNotification = useCallback((id: string) => {
    setNotifications((prev) => prev.filter((n) => n.id !== id));
  }, []);

  const addNotification = useCallback((notif: LiveNotification) => {
    setNotifications((prev) => {
      const next = [notif, ...prev];
      return next.slice(0, MAX_NOTIFICATIONS);
    });
  }, []);

  // ── Fetch pending bets ──────────────────────────────────────────────
  const fetchPendingBets = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/bets/history`);
      if (!res.ok) return;
      const data: BetHistory[] = await res.json();
      const pending = data.filter((b) => b.status === "PENDING");
      pendingBetsRef.current = pending;
    } catch {
      // silent
    }
  }, []);

  // ── Fetch live stats & detect changes ───────────────────────────────
  const fetchLiveStats = useCallback(async () => {
    const pending = pendingBetsRef.current;
    if (pending.length === 0) return;

    // Collect unique player_ids and game_ids from pending bet items
    const playerIds = new Set<number>();
    const gameIds = new Set<string>();
    const itemsByPlayer = new Map<number, BetHistoryItem[]>();

    for (const bet of pending) {
      for (const item of bet.items) {
        if (item.game_id) {
          playerIds.add(item.player_id);
          gameIds.add(item.game_id);
          const existing = itemsByPlayer.get(item.player_id) || [];
          existing.push(item);
          itemsByPlayer.set(item.player_id, existing);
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

      const prev = prevStatsRef.current;

      for (const [pidStr, stats] of Object.entries(liveData)) {
        // Only generate notifications for live games (status 2)
        if (stats.game_status !== 2) continue;

        const pid = parseInt(pidStr, 10);
        const betItems = itemsByPlayer.get(pid);
        if (!betItems) continue;

        const prevPlayerStats = prev[pidStr] || {};

        for (const item of betItems) {
          const liveKey = STAT_KEY_MAP[item.stat_key];
          if (!liveKey) continue;

          const currentValue: number = stats[liveKey] ?? 0;
          const prevValue: number = prevPlayerStats[liveKey] ?? 0;

          // Only notify if value increased and we have a previous baseline (skip first poll)
          if (
            initialPollDone.current &&
            currentValue > prevValue &&
            prevValue > 0
          ) {
            const progress = item.line > 0 ? currentValue / item.line : 0;
            const hitLine =
              item.selection === "OVER"
                ? currentValue > item.line
                : currentValue < item.line;

            addNotification({
              id: `${pid}-${item.stat_key}-${Date.now()}`,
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
              hitLine,
              timestamp: Date.now(),
            });
          }
        }

        // Update prev stats for this player
        const extracted: Record<string, number> = {};
        for (const key of Object.values(STAT_KEY_MAP)) {
          extracted[key] = stats[key] ?? 0;
        }
        prev[pidStr] = extracted;
      }

      prevStatsRef.current = prev;
      initialPollDone.current = true;
    } catch {
      // silent
    }
  }, [addNotification]);

  // ── Polling lifecycle ───────────────────────────────────────────────
  useEffect(() => {
    // Initial fetch
    fetchPendingBets();
    historyIntervalRef.current = setInterval(fetchPendingBets, HISTORY_POLL_MS);

    return () => {
      if (historyIntervalRef.current) clearInterval(historyIntervalRef.current);
    };
  }, [fetchPendingBets]);

  // Start/stop live polling based on pending bets
  useEffect(() => {
    const startLivePolling = async () => {
      // Wait for first bet fetch, then check
      await fetchPendingBets();
      if (pendingBetsRef.current.length > 0) {
        fetchLiveStats();
        liveIntervalRef.current = setInterval(fetchLiveStats, LIVE_POLL_MS);
      }
    };

    startLivePolling();

    // Re-check every HISTORY_POLL interval
    const recheckInterval = setInterval(async () => {
      const hadBets = pendingBetsRef.current.length > 0;
      await fetchPendingBets();
      const hasBets = pendingBetsRef.current.length > 0;

      if (hasBets && !liveIntervalRef.current) {
        initialPollDone.current = false;
        prevStatsRef.current = {};
        fetchLiveStats();
        liveIntervalRef.current = setInterval(fetchLiveStats, LIVE_POLL_MS);
      } else if (!hasBets && liveIntervalRef.current) {
        clearInterval(liveIntervalRef.current);
        liveIntervalRef.current = null;
        initialPollDone.current = false;
        prevStatsRef.current = {};
      }
    }, HISTORY_POLL_MS);

    return () => {
      clearInterval(recheckInterval);
      if (liveIntervalRef.current) clearInterval(liveIntervalRef.current);
    };
  }, [fetchPendingBets, fetchLiveStats]);

  return (
    <NotificationContext.Provider value={{ notifications, dismissNotification }}>
      {children}
    </NotificationContext.Provider>
  );
}

export function useNotifications(): NotificationContextValue {
  const ctx = useContext(NotificationContext);
  if (!ctx)
    throw new Error("useNotifications must be used within NotificationProvider");
  return ctx;
}
