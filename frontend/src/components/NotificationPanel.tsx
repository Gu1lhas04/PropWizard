import { motion, AnimatePresence, type PanInfo } from "framer-motion";
import { useNotifications, type LiveNotification } from "@/context/NotificationContext";
import { FiX, FiTrendingUp, FiTrendingDown } from "react-icons/fi";

// ── Stat icons / labels ──────────────────────────────────────────────

const STAT_EMOJI: Record<string, string> = {
  player_points: "🏀",
  player_rebounds: "📊",
  player_assists: "🎯",
  player_threes: "🔥",
  player_blocks: "🛡️",
  player_steals: "⚡",
  player_points_rebounds_assists: "💎",
  player_points_assists: "✨",
  player_points_rebounds: "💪",
  player_rebounds_assists: "🔄",
};

const STAT_SHORT: Record<string, string> = {
  player_points: "pts",
  player_rebounds: "reb",
  player_assists: "ast",
  player_threes: "3pm",
  player_blocks: "blk",
  player_steals: "stl",
  player_points_rebounds_assists: "p+r+a",
  player_points_assists: "p+a",
  player_points_rebounds: "p+r",
  player_rebounds_assists: "r+a",
};

// ── Progress Arc ─────────────────────────────────────────────────────

function ProgressArc({ progress, hit }: { progress: number; hit: boolean }) {
  const clamped = Math.min(progress, 1.2);
  const radius = 18;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference * (1 - clamped);

  return (
    <svg width="48" height="48" viewBox="0 0 48 48" className="shrink-0">
      {/* Background circle */}
      <circle
        cx="24"
        cy="24"
        r={radius}
        fill="none"
        stroke="var(--pw-border)"
        strokeWidth="3"
        opacity="0.3"
      />
      {/* Progress arc */}
      <motion.circle
        cx="24"
        cy="24"
        r={radius}
        fill="none"
        stroke={hit ? "var(--pw-success)" : "var(--pw-accent)"}
        strokeWidth="3"
        strokeLinecap="round"
        strokeDasharray={circumference}
        initial={{ strokeDashoffset: circumference }}
        animate={{ strokeDashoffset }}
        transition={{ duration: 0.8, ease: "easeOut" }}
        transform="rotate(-90 24 24)"
      />
      {/* Percentage text */}
      <text
        x="24"
        y="24"
        textAnchor="middle"
        dominantBaseline="central"
        fill={hit ? "var(--pw-success)" : "var(--pw-text)"}
        fontSize="10"
        fontWeight="700"
      >
        {Math.round(clamped * 100)}%
      </text>
    </svg>
  );
}

// ── Countdown bar ────────────────────────────────────────────────────

function CountdownBar({ timestamp, ttl }: { timestamp: number; ttl: number }) {
  return (
    <div className="absolute bottom-0 left-0 right-0 h-[2px] overflow-hidden rounded-b-xl">
      <motion.div
        className="h-full"
        style={{ backgroundColor: "var(--pw-accent)" }}
        initial={{ width: "100%" }}
        animate={{ width: "0%" }}
        transition={{ duration: ttl / 1000, ease: "linear" }}
      />
    </div>
  );
}

// ── Single Notification Card ─────────────────────────────────────────

function NotificationCard({
  notification,
  index,
  onDismiss,
}: {
  notification: LiveNotification;
  index: number;
  onDismiss: (id: string) => void;
}) {
  const n = notification;
  const isStacked = index > 0;
  const emoji = STAT_EMOJI[n.statKey] || "📈";
  const statShort = STAT_SHORT[n.statKey] || n.statLabel;

  const handleDragEnd = (_: any, info: PanInfo) => {
    if (info.offset.x > 100) {
      onDismiss(n.id);
    }
  };

  return (
    <motion.div
      layout
      initial={{ x: 80, opacity: 0, scale: 0.9 }}
      animate={{
        x: 0,
        opacity: isStacked ? 0.7 : 1,
        scale: isStacked ? 0.95 : 1,
      }}
      exit={{ x: 200, opacity: 0, scale: 0.9 }}
      transition={{ type: "spring", stiffness: 400, damping: 30 }}
      drag="x"
      dragConstraints={{ left: 0, right: 0 }}
      dragElastic={0.3}
      onDragEnd={handleDragEnd}
      className="relative rounded-xl overflow-hidden cursor-grab active:cursor-grabbing"
      style={{
        background: "var(--pw-surface)",
        backdropFilter: "blur(20px)",
        WebkitBackdropFilter: "blur(20px)",
        border: n.hitLine
          ? "1px solid var(--pw-success)"
          : "1px solid var(--pw-border)",
        boxShadow: n.hitLine
          ? "0 0 20px rgba(34, 197, 94, 0.2), var(--pw-glow)"
          : "var(--pw-glow)",
      }}
    >
      <div className="p-3 flex gap-3 items-start">
        {/* Player image */}
        <div
          className="w-10 h-10 rounded-full overflow-hidden shrink-0 border-2"
          style={{
            borderColor: n.hitLine ? "var(--pw-success)" : "var(--pw-accent)",
          }}
        >
          {n.playerImage ? (
            <img
              src={n.playerImage}
              alt={n.playerName}
              className="w-full h-full object-cover"
            />
          ) : (
            <div
              className="w-full h-full flex items-center justify-center text-xs font-bold"
              style={{
                backgroundColor: "var(--pw-accent-soft)",
                color: "var(--pw-accent)",
              }}
            >
              {n.playerName.charAt(0)}
            </div>
          )}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          {/* Header */}
          <div className="flex items-center gap-2 mb-1">
            <span
              className="font-semibold text-sm truncate"
              style={{ color: "var(--pw-text)" }}
            >
              {n.playerName}
            </span>
            <span
              className="text-[10px] px-1.5 py-0.5 rounded font-medium shrink-0"
              style={{
                backgroundColor: "var(--pw-accent-soft)",
                color: "var(--pw-accent)",
              }}
            >
              {n.teamAbbr}
            </span>
          </div>

          {/* Stat update line */}
          <div className="flex items-center gap-1.5 text-xs mb-1.5">
            <span>{emoji}</span>
            <span style={{ color: "var(--pw-text-secondary)" }}>
              Agora com{" "}
              <strong style={{ color: "var(--pw-text)" }}>
                {n.currentValue} {statShort}
              </strong>
            </span>
          </div>

          {/* Line + selection */}
          <div className="flex items-center gap-2 text-[11px]">
            <span
              className="px-1.5 py-0.5 rounded font-semibold"
              style={{
                backgroundColor:
                  n.selection === "OVER"
                    ? "rgba(34, 197, 94, 0.15)"
                    : "rgba(239, 68, 68, 0.15)",
                color:
                  n.selection === "OVER"
                    ? "var(--pw-success)"
                    : "var(--pw-danger)",
              }}
            >
              {n.selection === "OVER" ? (
                <FiTrendingUp className="inline w-3 h-3 mr-0.5" />
              ) : (
                <FiTrendingDown className="inline w-3 h-3 mr-0.5" />
              )}
              {n.selection}
            </span>
            <span style={{ color: "var(--pw-text-secondary)" }}>
              Linha: {n.line}
            </span>
            <span
              className="ml-auto font-medium"
              style={{ color: "var(--pw-accent)" }}
            >
              @{n.odds.toFixed(2)}
            </span>
          </div>

          {/* Hit line indicator */}
          {n.hitLine && (
            <motion.div
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-1.5 text-[11px] font-bold flex items-center gap-1"
              style={{ color: "var(--pw-success)" }}
            >
              <motion.span
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ repeat: Infinity, duration: 1.5 }}
              >
                ✓
              </motion.span>
              Linha ultrapassada!
            </motion.div>
          )}
        </div>

        {/* Progress arc */}
        <ProgressArc progress={n.progress} hit={n.hitLine} />

        {/* Close button */}
        <button
          onClick={(e) => {
            e.stopPropagation();
            onDismiss(n.id);
          }}
          className="absolute top-2 right-2 p-0.5 rounded-full transition-colors hover:opacity-80 cursor-pointer"
          style={{ color: "var(--pw-text-secondary)" }}
        >
          <FiX className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Linear progress bar at bottom */}
      <div
        className="h-[3px] w-full"
        style={{ backgroundColor: "var(--pw-border)", opacity: 0.3 }}
      >
        <motion.div
          className="h-full"
          style={{
            backgroundColor: n.hitLine
              ? "var(--pw-success)"
              : "var(--pw-accent)",
          }}
          initial={{ width: 0 }}
          animate={{
            width: `${Math.min(n.progress * 100, 100)}%`,
          }}
          transition={{ duration: 0.6, ease: "easeOut" }}
        />
      </div>

      {/* Countdown timer bar */}
      <CountdownBar timestamp={n.timestamp} ttl={6000} />
    </motion.div>
  );
}

// ── Main Panel ───────────────────────────────────────────────────────

export default function NotificationPanel() {
  const { notifications, dismissNotification } = useNotifications();

  return (
    <div className="fixed top-4 right-4 z-[60] w-[380px] flex flex-col gap-2 pointer-events-none max-md:w-[calc(100vw-2rem)] max-md:right-4">
      <AnimatePresence mode="popLayout">
        {notifications.map((n, i) => (
          <div key={n.id} className="pointer-events-auto">
            <NotificationCard
              notification={n}
              index={i}
              onDismiss={dismissNotification}
            />
          </div>
        ))}
      </AnimatePresence>
    </div>
  );
}
