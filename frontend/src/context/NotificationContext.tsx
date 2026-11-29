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

interface NotificationContextValue {
  notifications: LiveNotification[];
  dismissNotification: (id: string) => void;
  addNotification: (n: LiveNotification) => void;
}

const NotificationContext = createContext<NotificationContextValue | null>(null);

const MAX_NOTIFICATIONS = 3;
const NOTIFICATION_TTL_MS = 6_000;

const STAT_LABELS: Record<string, string> = {
  player_points: "PTS",
  player_rebounds: "REB",
  player_assists: "AST",
  player_threes: "3PM",
  player_blocks: "BLK",
  player_steals: "STL",
  player_points_rebounds_assists: "P+R+A",
  player_points_assists: "P+A",
  player_points_rebounds: "P+R",
  player_rebounds_assists: "R+A",
};

function sendNativeNotification(notif: LiveNotification) {
  if (typeof window === "undefined") return;
  if (!("Notification" in window)) return;
  if (Notification.permission !== "granted") return;

  const statShort = STAT_LABELS[notif.statKey] ?? notif.statLabel;
  const pct = Math.round(Math.min(notif.progress, 1.5) * 100);

  let title: string;
  let body: string;

  if (notif.hitLine) {
    title = `✅ Linha ultrapassada! — ${notif.playerName}`;
    body = `${statShort} ${notif.currentValue}/${notif.line} (${pct}%) · ${notif.selection} @${notif.odds.toFixed(2)}`;
  } else {
    title = `🏀 ${notif.playerName} · ${statShort}`;
    body = `${notif.currentValue}/${notif.line} (${pct}%) · ${notif.selection} @${notif.odds.toFixed(2)}`;
  }

  try {
    // renotify existe nos browsers mas ainda não nos tipos DOM do TypeScript
    const options: NotificationOptions & { renotify?: boolean } = {
      body,
      icon: notif.playerImage ?? undefined,
      tag: `propwizard-${notif.playerName}-${notif.statKey}`, // replaces previous same-player notif
      renotify: true,
    };
    const n = new Notification(title, options);
    // Auto-close after TTL
    setTimeout(() => n.close(), NOTIFICATION_TTL_MS);
  } catch {
    // Some browsers reject Notification constructor in certain contexts
  }
}

export function NotificationProvider({ children }: { children: ReactNode }) {
  const [notifications, setNotifications] = useState<LiveNotification[]>([]);
  const permissionRequestedRef = useRef(false);

  // Request notification permission once on mount
  useEffect(() => {
    if (permissionRequestedRef.current) return;
    permissionRequestedRef.current = true;
    if ("Notification" in window && Notification.permission === "default") {
      Notification.requestPermission();
    }
  }, []);

  // Auto-dismiss in-app notifications after TTL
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
    // Always add to in-app panel
    setNotifications((prev) => [notif, ...prev].slice(0, MAX_NOTIFICATIONS));

    // Also fire native OS notification when tab is not focused
    if (!document.hasFocus()) {
      sendNativeNotification(notif);
    }
  }, []);

  return (
    <NotificationContext.Provider value={{ notifications, dismissNotification, addNotification }}>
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
