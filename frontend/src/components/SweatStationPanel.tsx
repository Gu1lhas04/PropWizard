import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { FiX, FiClock, FiActivity } from "react-icons/fi";
import { useSweatStation, type SweatBet, type SweatBetProp } from "@/context/SweatStationContext";

// ── Helpers ─────────────────────────────────────────────────────────────

function useCountdown(gameDate: string | null, active: boolean) {
  const [text, setText] = useState("");

  useEffect(() => {
    if (!active || !gameDate) {
      setText("");
      return;
    }

    const update = () => {
      const diff = new Date(gameDate).getTime() - Date.now();
      if (diff <= 0) {
        setText("A comecar...");
        return;
      }
      const h = Math.floor(diff / 3_600_000);
      const m = Math.floor((diff % 3_600_000) / 60_000);
      setText(h > 0 ? `Comeca em ${h}h ${m}m` : `Comeca em ${m}m`);
    };

    update();
    const id = setInterval(update, 30_000);
    return () => clearInterval(id);
  }, [gameDate, active]);

  return text;
}

function formatClock(clock: string): string {
  const match = clock.match(/PT(\d+)M([\d.]+)S/);
  if (!match) return clock;
  const mins = match[1];
  const secs = Math.floor(parseFloat(match[2])).toString().padStart(2, "0");
  return `${mins}:${secs}`;
}

// ── Single Prop Item (inside a bet card) ────────────────────────────────

function PropItemLive({ prop }: { prop: SweatBetProp }) {
  const isOver = prop.selection === "OVER";
  const progressPct = Math.min(prop.progress * 100, 100);
  const progressGood =
    (isOver && prop.progress >= 1) || (!isOver && prop.progress < 1);

  return (
    <div
      className="rounded-lg p-3"
      style={{ backgroundColor: "var(--pw-bg)", border: "1px solid var(--pw-border)" }}
    >
      <div className="flex items-center gap-2.5 mb-2">
        <img
          src={prop.playerImage || "https://via.placeholder.com/28"}
          alt={prop.playerName}
          className="w-7 h-7 rounded-full object-cover"
        />
        <div className="flex-1 min-w-0">
          <span className="font-semibold text-sm" style={{ color: "var(--pw-text)" }}>
            {prop.playerName}
          </span>
          <div className="flex items-center gap-1 text-xs" style={{ color: "var(--pw-text-muted)" }}>
            {prop.opponentImage && (
              <img src={prop.opponentImage} alt={prop.opponent} className="w-3.5 h-3.5 object-contain" />
            )}
            <span>vs {prop.opponent}</span>
          </div>
        </div>
        <div
          className="text-[10px] font-bold px-1.5 py-0.5 rounded-full animate-pulse"
          style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
        >
          Q{prop.period} {formatClock(prop.clock)}
        </div>
      </div>

      {/* Stat + progress */}
      <div className="flex items-center justify-between mb-1.5 text-sm">
        <span style={{ color: "var(--pw-text-muted)" }}>{prop.statLabel}</span>
        <span className="font-bold" style={{ color: "var(--pw-text)" }}>
          {prop.currentValue}{" "}
          <span className="font-normal text-xs" style={{ color: "var(--pw-text-muted)" }}>/ {prop.line}</span>
        </span>
      </div>

      <div className="w-full rounded-full h-1.5 mb-2" style={{ backgroundColor: "var(--pw-progress-bg)" }}>
        <motion.div
          className="h-1.5 rounded-full"
          initial={{ width: 0 }}
          animate={{ width: `${progressPct}%` }}
          transition={{ duration: 0.6, ease: "easeOut" }}
          style={{ backgroundColor: progressGood ? "var(--pw-success)" : "var(--pw-warning, #f59e0b)" }}
        />
      </div>

      <div className="flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <span
            className="font-bold px-1.5 py-0.5 rounded"
            style={{
              backgroundColor: prop.onPace ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
              color: prop.onPace ? "var(--pw-success-text)" : "var(--pw-danger-text)",
            }}
          >
            {prop.onPace ? "On Pace" : "Behind"}
          </span>
          <span style={{ color: "var(--pw-text-muted)" }}>Proj: {prop.projectedValue.toFixed(1)}</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span
            className="font-bold px-1.5 py-0.5 rounded"
            style={{
              backgroundColor: isOver ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
              color: isOver ? "var(--pw-success-text)" : "var(--pw-danger-text)",
            }}
          >
            {prop.selection}
          </span>
          <span style={{ color: "var(--pw-text-secondary)" }}>{prop.odds.toFixed(2)}</span>
        </div>
      </div>
    </div>
  );
}

function PropItemScheduled({ prop }: { prop: SweatBetProp }) {
  const isOver = prop.selection === "OVER";
  const countdown = useCountdown(prop.gameDate, prop.gameStatus === 1);

  return (
    <div
      className="rounded-lg p-3"
      style={{ backgroundColor: "var(--pw-bg)", border: "1px solid var(--pw-border)", opacity: 0.9 }}
    >
      <div className="flex items-center gap-2.5 mb-2">
        <img
          src={prop.playerImage || "https://via.placeholder.com/28"}
          alt={prop.playerName}
          className="w-7 h-7 rounded-full object-cover"
        />
        <div className="flex-1 min-w-0">
          <span className="font-semibold text-sm" style={{ color: "var(--pw-text)" }}>
            {prop.playerName}
          </span>
          <div className="flex items-center gap-1 text-xs" style={{ color: "var(--pw-text-muted)" }}>
            {prop.opponentImage && (
              <img src={prop.opponentImage} alt={prop.opponent} className="w-3.5 h-3.5 object-contain" />
            )}
            <span>vs {prop.opponent}</span>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <span
            className="px-1.5 py-0.5 rounded font-medium"
            style={{ backgroundColor: "var(--pw-badge-bg)", color: "var(--pw-badge-text)" }}
          >
            {prop.statLabel}
          </span>
          <span style={{ color: "var(--pw-text-secondary)" }}>{prop.line}</span>
          <span
            className="font-bold px-1.5 py-0.5 rounded"
            style={{
              backgroundColor: isOver ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
              color: isOver ? "var(--pw-success-text)" : "var(--pw-danger-text)",
            }}
          >
            {prop.selection}
          </span>
        </div>
        <span style={{ color: "var(--pw-text-secondary)" }}>{prop.odds.toFixed(2)}</span>
      </div>

      {countdown && (
        <div className="flex items-center gap-1.5 text-xs mt-2" style={{ color: "var(--pw-text-muted)" }}>
          <FiClock className="w-3.5 h-3.5" />
          {countdown}
        </div>
      )}
    </div>
  );
}

function PropItemFinal({ prop }: { prop: SweatBetProp }) {
  const isOver = prop.selection === "OVER";
  const won = prop.result === "WON";

  return (
    <div
      className="rounded-lg p-3"
      style={{
        backgroundColor: "var(--pw-bg)",
        border: `1px solid ${won ? "var(--pw-success)" : "var(--pw-danger)"}`,
        opacity: 0.85,
      }}
    >
      <div className="flex items-center gap-2.5 mb-1.5">
        <img
          src={prop.playerImage || "https://via.placeholder.com/28"}
          alt={prop.playerName}
          className="w-7 h-7 rounded-full object-cover"
        />
        <div className="flex-1 min-w-0">
          <span className="font-semibold text-sm" style={{ color: "var(--pw-text)" }}>
            {prop.playerName}
          </span>
        </div>
        <span
          className="text-[10px] font-bold px-2 py-0.5 rounded-full"
          style={{
            backgroundColor: won ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
            color: won ? "var(--pw-success-text)" : "var(--pw-danger-text)",
          }}
        >
          {won ? "WON" : "LOST"}
        </span>
      </div>
      <div className="flex items-center justify-between text-xs">
        <span style={{ color: "var(--pw-text-secondary)" }}>
          {prop.statLabel}: {prop.currentValue} / {prop.line}
        </span>
        <span
          className="font-bold px-1.5 py-0.5 rounded"
          style={{
            backgroundColor: isOver ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
            color: isOver ? "var(--pw-success-text)" : "var(--pw-danger-text)",
          }}
        >
          {prop.selection}
        </span>
      </div>
    </div>
  );
}

function PropItem({ prop }: { prop: SweatBetProp }) {
  if (prop.gameStatus === 3) return <PropItemFinal prop={prop} />;
  if (prop.gameStatus === 2) return <PropItemLive prop={prop} />;
  return <PropItemScheduled prop={prop} />;
}

// ── Bet Card (groups all items of a bet) ────────────────────────────────

function BetCard({ bet }: { bet: SweatBet }) {
  const isParlay = bet.items.length > 1;
  const hasLive = bet.items.some((i) => i.gameStatus === 2);

  return (
    <div
      className="rounded-xl overflow-hidden"
      style={{
        backgroundColor: "var(--pw-surface-alt)",
        border: "1px solid var(--pw-border)",
      }}
    >
      {/* Bet header */}
      <div
        className="flex items-center justify-between px-4 py-2.5"
        style={{ borderBottom: "1px solid var(--pw-border)" }}
      >
        <div className="flex items-center gap-2">
          <span className="font-bold text-sm" style={{ color: "var(--pw-text)" }}>
            {isParlay ? `Multipla (${bet.items.length})` : "Simples"}
          </span>
          {hasLive && (
            <span
              className="px-1.5 py-0.5 rounded-full text-[10px] font-bold animate-pulse"
              style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
            >
              LIVE
            </span>
          )}
        </div>
        <div className="flex items-center gap-3 text-xs" style={{ color: "var(--pw-text-muted)" }}>
          <span>&euro;{bet.wager.toFixed(2)}</span>
          <span>Odds: {bet.totalOdds.toFixed(2)}</span>
          <span className="font-semibold" style={{ color: "var(--pw-success-text)" }}>
            &euro;{bet.payout.toFixed(2)}
          </span>
        </div>
      </div>

      {/* Items */}
      <div className="p-3 space-y-2">
        {bet.items.map((prop) => (
          <PropItem
            key={`${prop.playerId}-${prop.statKey}`}
            prop={prop}
          />
        ))}
      </div>
    </div>
  );
}

// ── Panel Component ─────────────────────────────────────────────────────

export default function SweatStationPanel() {
  const { activeBets, isSweatOpen, setSweatOpen, hasLiveGames, totalPropCount } = useSweatStation();

  return (
    <AnimatePresence>
      {isSweatOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setSweatOpen(false)}
            className="fixed inset-0 bg-black/40 z-40"
          />

          {/* Panel */}
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 30, stiffness: 300 }}
            className="fixed right-0 top-0 h-full w-full max-w-md shadow-2xl z-50 flex flex-col"
            style={{
              backgroundColor: "var(--pw-surface)",
              color: "var(--pw-text)",
            }}
          >
            {/* Header */}
            <div
              className="flex items-center justify-between px-5 py-4"
              style={{
                backgroundColor: "var(--pw-surface-alt)",
                borderBottom: "1px solid var(--pw-border)",
              }}
            >
              <div className="flex items-center gap-2">
                <FiActivity className="w-5 h-5" style={{ color: "var(--pw-accent)" }} />
                <h2 className="text-lg font-bold">Sweat Station</h2>
                {hasLiveGames && (
                  <span
                    className="px-2 py-0.5 rounded-full text-xs font-bold animate-pulse"
                    style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
                  >
                    LIVE
                  </span>
                )}
                {totalPropCount > 0 && (
                  <span
                    className="text-xs font-bold px-2 py-0.5 rounded-full"
                    style={{
                      backgroundColor: "var(--pw-accent)",
                      color: "var(--pw-accent-text)",
                    }}
                  >
                    {totalPropCount}
                  </span>
                )}
              </div>
              <button
                onClick={() => setSweatOpen(false)}
                className="p-2 rounded-lg transition-colors cursor-pointer"
                style={{ color: "var(--pw-text-secondary)" }}
              >
                <FiX className="w-5 h-5" />
              </button>
            </div>

            {/* Bets List */}
            <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
              {activeBets.length === 0 ? (
                <div
                  className="flex flex-col items-center justify-center h-full"
                  style={{ color: "var(--pw-text-muted)" }}
                >
                  <FiActivity className="w-10 h-10 mb-3 opacity-30" />
                  <p className="text-sm">Sem apostas ativas</p>
                  <p className="text-xs mt-1">As tuas apostas PENDING aparecem aqui</p>
                </div>
              ) : (
                activeBets.map((bet) => (
                  <BetCard key={bet.betId} bet={bet} />
                ))
              )}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
