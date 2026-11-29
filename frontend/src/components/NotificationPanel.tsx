import { motion, AnimatePresence, type PanInfo } from "framer-motion";
import { useNotifications, type LiveNotification } from "@/context/NotificationContext";
import { FiX, FiTrendingUp, FiTrendingDown, FiZap } from "react-icons/fi";

// ── Stat meta ────────────────────────────────────────────────────────────────

const STAT_META: Record<string, { emoji: string; short: string; color: string }> = {
  player_points:                    { emoji: "🏀", short: "PTS",   color: "#f97316" },
  player_rebounds:                  { emoji: "💪", short: "REB",   color: "#06b6d4" },
  player_assists:                   { emoji: "🎯", short: "AST",   color: "#a78bfa" },
  player_threes:                    { emoji: "🔥", short: "3PM",   color: "#f59e0b" },
  player_blocks:                    { emoji: "🛡️", short: "BLK",  color: "#10b981" },
  player_steals:                    { emoji: "⚡", short: "STL",   color: "#ec4899" },
  player_points_rebounds_assists:   { emoji: "💎", short: "P+R+A", color: "#7aa2f7" },
  player_points_assists:            { emoji: "✨", short: "P+A",   color: "#818cf8" },
  player_points_rebounds:           { emoji: "💪", short: "P+R",   color: "#fb923c" },
  player_rebounds_assists:          { emoji: "🔄", short: "R+A",   color: "#34d399" },
};

// ── Countdown bar ────────────────────────────────────────────────────────────

function CountdownBar({ ttl, accent }: { ttl: number; accent: string }) {
  return (
    <div className="absolute top-0 left-0 right-0 h-[3px] overflow-hidden rounded-t-2xl">
      <motion.div
        className="h-full origin-left"
        style={{ backgroundColor: accent }}
        initial={{ scaleX: 1 }}
        animate={{ scaleX: 0 }}
        transition={{ duration: ttl / 1000, ease: "linear" }}
      />
    </div>
  );
}

// ── Circular progress ring around the photo ──────────────────────────────────

function PhotoRing({
  src,
  name,
  progress,
  accent,
  hit,
}: {
  src: string | null;
  name: string;
  progress: number;
  accent: string;
  hit: boolean;
}) {
  const size = 56;
  const radius = 24;
  const circ = 2 * Math.PI * radius;
  const clamped = Math.min(progress, 1);

  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        className="absolute inset-0"
      >
        {/* Track */}
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none"
          stroke="rgba(255,255,255,0.08)" strokeWidth="3" />
        {/* Progress */}
        <motion.circle
          cx={size / 2} cy={size / 2} r={radius}
          fill="none"
          stroke={hit ? "#22c55e" : accent}
          strokeWidth="3"
          strokeLinecap="round"
          strokeDasharray={circ}
          initial={{ strokeDashoffset: circ }}
          animate={{ strokeDashoffset: circ * (1 - clamped) }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </svg>

      {/* Photo */}
      <div
        className="absolute inset-[5px] rounded-full overflow-hidden"
        style={{ border: `1px solid ${hit ? "#22c55e40" : accent + "30"}` }}
      >
        {src ? (
          <img src={src} alt={name} className="w-full h-full object-cover" />
        ) : (
          <div
            className="w-full h-full flex items-center justify-center text-base font-black"
            style={{ background: accent + "22", color: accent }}
          >
            {name.charAt(0)}
          </div>
        )}
      </div>

      {/* Hit checkmark */}
      {hit && (
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: "spring", stiffness: 500, damping: 20, delay: 0.3 }}
          className="absolute -bottom-1 -right-1 w-5 h-5 rounded-full flex items-center justify-center text-white text-[10px] font-black"
          style={{ background: "#22c55e", boxShadow: "0 0 8px #22c55e80" }}
        >
          ✓
        </motion.div>
      )}
    </div>
  );
}

// ── Single Notification Card ─────────────────────────────────────────────────

function NotificationCard({
  notification: n,
  index,
  onDismiss,
}: {
  notification: LiveNotification;
  index: number;
  onDismiss: (id: string) => void;
}) {
  const meta = STAT_META[n.statKey] ?? { emoji: "📈", short: n.statLabel, color: "#7aa2f7" };
  const isOver = n.selection === "OVER";
  const pct = Math.round(Math.min(n.progress, 1.5) * 100);
  const isStacked = index > 0;

  const accent = n.hitLine ? "#22c55e" : meta.color;
  const bgGlow = n.hitLine
    ? "rgba(34,197,94,0.07)"
    : meta.color + "0a";

  const handleDragEnd = (_: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
    if (info.offset.x > 90) onDismiss(n.id);
  };

  return (
    <motion.div
      layout
      initial={{ x: 120, opacity: 0, scale: 0.92 }}
      animate={{
        x: 0,
        opacity: isStacked ? 0.65 : 1,
        scale: isStacked ? 0.94 : 1,
        y: isStacked ? -6 : 0,
      }}
      exit={{ x: 200, opacity: 0, scale: 0.88, transition: { duration: 0.2 } }}
      transition={{ type: "spring", stiffness: 380, damping: 32 }}
      drag="x"
      dragConstraints={{ left: 0, right: 0 }}
      dragElastic={0.25}
      onDragEnd={handleDragEnd}
      className="relative rounded-2xl overflow-hidden cursor-grab active:cursor-grabbing select-none"
      style={{
        background: `linear-gradient(135deg, var(--pw-surface) 60%, ${bgGlow} 100%)`,
        border: `1px solid ${n.hitLine ? "#22c55e35" : "var(--pw-border)"}`,
        boxShadow: n.hitLine
          ? `0 8px 32px rgba(34,197,94,0.18), 0 2px 8px rgba(0,0,0,0.3)`
          : `0 4px 20px rgba(0,0,0,0.25)`,
      }}
    >
      {/* Top countdown bar */}
      <CountdownBar ttl={6000} accent={accent} />

      {/* Left accent strip */}
      <div
        className="absolute left-0 top-0 bottom-0 w-[3px]"
        style={{ background: `linear-gradient(to bottom, ${accent}, ${accent}44)` }}
      />

      <div className="pl-4 pr-3 pt-4 pb-3">
        {/* Row 1: photo + name + close */}
        <div className="flex items-start gap-3">
          <PhotoRing
            src={n.playerImage}
            name={n.playerName}
            progress={n.progress}
            accent={meta.color}
            hit={n.hitLine}
          />

          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between gap-1">
              <div className="min-w-0">
                <p className="font-black text-sm leading-tight truncate" style={{ color: "var(--pw-text)" }}>
                  {n.playerName}
                </p>
                <div className="flex items-center gap-1.5 mt-0.5">
                  <span
                    className="text-[10px] font-bold px-1.5 py-0.5 rounded"
                    style={{ background: meta.color + "22", color: meta.color }}
                  >
                    {n.teamAbbr}
                  </span>
                  <span className="text-[10px]" style={{ color: "var(--pw-text-muted)" }}>
                    {meta.emoji} {meta.short}
                  </span>
                </div>
              </div>

              <button
                onClick={(e) => { e.stopPropagation(); onDismiss(n.id); }}
                className="p-1 rounded-full cursor-pointer shrink-0 transition-opacity hover:opacity-60 mt-0.5"
                style={{ color: "var(--pw-text-muted)" }}
              >
                <FiX className="w-3.5 h-3.5" />
              </button>
            </div>

            {/* Row 2: big stat value + selection */}
            <div className="flex items-baseline gap-2 mt-2">
              <motion.span
                key={n.currentValue}
                initial={{ y: -8, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                className="text-3xl font-black tabular-nums leading-none"
                style={{ color: accent }}
              >
                {n.currentValue}
              </motion.span>
              <span className="text-sm font-bold" style={{ color: "var(--pw-text-muted)" }}>
                / {n.line}
              </span>
              <span
                className="ml-auto flex items-center gap-0.5 text-xs font-black px-2 py-1 rounded-lg"
                style={{
                  background: isOver ? "rgba(34,197,94,0.12)" : "rgba(239,68,68,0.12)",
                  color: isOver ? "#22c55e" : "#ef4444",
                }}
              >
                {isOver ? <FiTrendingUp className="w-3 h-3" /> : <FiTrendingDown className="w-3 h-3" />}
                {n.selection}
              </span>
            </div>
          </div>
        </div>

        {/* Row 3: progress bar + pct + hit label */}
        <div className="mt-3">
          <div className="flex items-center justify-between mb-1.5">
            <div className="flex items-center gap-1.5">
              {n.hitLine ? (
                <motion.span
                  initial={{ opacity: 0, x: -4 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="text-xs font-black flex items-center gap-1"
                  style={{ color: "#22c55e" }}
                >
                  <FiZap className="w-3 h-3" />
                  Linha ultrapassada!
                </motion.span>
              ) : (
                <span className="text-[11px]" style={{ color: "var(--pw-text-muted)" }}>
                  Progresso
                </span>
              )}
            </div>
            <span className="text-xs font-black tabular-nums" style={{ color: accent }}>
              {pct}%
            </span>
          </div>

          {/* Bar */}
          <div className="relative h-2 rounded-full overflow-hidden" style={{ background: "var(--pw-progress-bg)" }}>
            <motion.div
              className="absolute inset-y-0 left-0 rounded-full"
              style={{
                background: n.hitLine
                  ? "linear-gradient(90deg, #16a34a, #22c55e)"
                  : `linear-gradient(90deg, ${meta.color}aa, ${meta.color})`,
              }}
              initial={{ width: 0 }}
              animate={{ width: `${Math.min(n.progress * 100, 100)}%` }}
              transition={{ duration: 0.7, ease: "easeOut" }}
            />
            {/* Glow pulse when hit */}
            {n.hitLine && (
              <motion.div
                className="absolute inset-0 rounded-full"
                style={{ background: "linear-gradient(90deg, #16a34a, #22c55e)" }}
                animate={{ opacity: [0.6, 1, 0.6] }}
                transition={{ repeat: Infinity, duration: 1.2 }}
              />
            )}
          </div>
        </div>

        {/* Row 4: odds */}
        <div className="flex items-center justify-between mt-2">
          <span className="text-[11px]" style={{ color: "var(--pw-text-muted)" }}>
            odds
          </span>
          <span className="text-xs font-black" style={{ color: "var(--pw-accent)" }}>
            @{n.odds.toFixed(2)}
          </span>
        </div>
      </div>
    </motion.div>
  );
}

// ── Main Panel ────────────────────────────────────────────────────────────────

export default function NotificationPanel() {
  const { notifications, dismissNotification } = useNotifications();

  return (
    <div className="fixed top-4 right-4 z-[60] w-[340px] flex flex-col gap-2 pointer-events-none max-md:w-[calc(100vw-2rem)]">
      <AnimatePresence mode="popLayout">
        {notifications.map((n, i) => (
          <div key={n.id} className="pointer-events-auto">
            <NotificationCard notification={n} index={i} onDismiss={dismissNotification} />
          </div>
        ))}
      </AnimatePresence>
    </div>
  );
}
