import { useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { FiX, FiTrash2, FiCheck, FiAlertCircle } from "react-icons/fi";
import { useBetSlip } from "@/context/BetSlipContext";
import { useWallet } from "@/context/WalletContext";
import { ShareBetButton } from "./ShareBetButton";
import type { ShareBet } from "../lib/shareBetImage";

export default function BetSlip() {
  const { items, isOpen, setOpen, removeItem, clearSlip, totalOdds } = useBetSlip();
  const { placeBet, balance } = useWallet();
  const [stake, setStake] = useState("");
  const [showSuccess, setShowSuccess] = useState(false);
  // aposta acabada de fazer, para o botão de partilhar (o boletim esvazia-se)
  const [placed, setPlaced] = useState<ShareBet | null>(null);
  const closeTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Ao fechar o boletim (também à mão, depois de partilhar), limpar a confirmação.
  if (!isOpen && placed) {
    setShowSuccess(false);
    setPlaced(null);
    setStake("");
  }
  const [isProcessing, setIsProcessing] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const stakeNum = parseFloat(stake) || 0;
  const potentialWin = stakeNum * totalOdds;

  const handleBet = async () => {
    if (items.length === 0 || stakeNum <= 0) return;

    if (stakeNum > balance) {
      setErrorMsg("Saldo insuficiente");
      setTimeout(() => setErrorMsg(""), 3000);
      return;
    }

    setIsProcessing(true);
    const success = await placeBet(stakeNum, items);
    setIsProcessing(false);

    if (success) {
      setPlaced({
        total_odds: totalOdds,
        status: "PENDING",
        selections: items.map((i) => ({
          player_name: i.player_name,
          player_image: i.player_image,
          stat: i.stat_label,
          line: i.line,
          selection: i.selection === "under" ? "UNDER" : "OVER",
          odds: i.odds,
          opponent: i.opponent_team,
          is_home: i.is_home,
          game_time: i.game_datetime ?? i.game_date,
        })),
      });
      setShowSuccess(true);
      closeTimer.current = setTimeout(() => {
        setStake("");
        setShowSuccess(false);
        setPlaced(null);
        setOpen(false);
      }, 4000);
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setOpen(false)}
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
                <h2 className="text-lg font-bold">Boletim</h2>
                {items.length > 0 && (
                  <span
                    className="text-xs font-bold px-2 py-0.5 rounded-full"
                    style={{
                      backgroundColor: "var(--pw-accent)",
                      color: "var(--pw-accent-text)",
                    }}
                  >
                    {items.length}
                  </span>
                )}
              </div>
              <button
                onClick={() => setOpen(false)}
                className="p-2 rounded-lg transition-colors cursor-pointer"
                style={{ color: "var(--pw-text-secondary)" }}
                disabled={isProcessing}
              >
                <FiX className="w-5 h-5" />
              </button>
            </div>

            {/* Feedback Messages */}
            {showSuccess && (
              <div
                className="flex items-center justify-center gap-2 py-4 font-semibold"
                style={{ backgroundColor: "var(--pw-success-bg)", color: "var(--pw-success-text)" }}
              >
                <FiCheck className="w-5 h-5" />
                Aposta registada!
                {placed && (
                  <span
                    onClickCapture={() => {
                      // quem vai partilhar não quer que o boletim feche a meio
                      if (closeTimer.current) clearTimeout(closeTimer.current);
                    }}
                  >
                    <ShareBetButton bet={placed} className="ml-2" />
                  </span>
                )}
              </div>
            )}
            {errorMsg && (
              <div
                className="flex items-center justify-center gap-2 py-4 font-semibold"
                style={{ backgroundColor: "var(--pw-danger-bg)", color: "var(--pw-danger-text)" }}
              >
                <FiAlertCircle className="w-5 h-5" />
                {errorMsg}
              </div>
            )}

            {/* Items List */}
            <div className="flex-1 overflow-y-auto px-5 py-4 space-y-3">
              {items.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full" style={{ color: "var(--pw-text-muted)" }}>
                  <p className="text-sm">Boletim vazio</p>
                  <p className="text-xs mt-1">Adiciona props para comecar</p>
                </div>
              ) : (
                items.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl p-4 relative group"
                    style={{
                      backgroundColor: "var(--pw-surface-alt)",
                      border: "1px solid var(--pw-border)",
                    }}
                  >
                    <button
                      onClick={() => removeItem(item.id)}
                      className="absolute top-2 right-2 p-1 rounded-md opacity-0 group-hover:opacity-100 transition-all cursor-pointer"
                      style={{ color: "var(--pw-danger)" }}
                      disabled={isProcessing}
                    >
                      <FiX className="w-4 h-4" />
                    </button>

                    <div className="flex items-center gap-3 mb-2">
                      <img
                        src={item.player_image || "https://via.placeholder.com/32"}
                        alt={item.player_name}
                        className="w-8 h-8 rounded-full object-cover"
                      />
                      <div className="flex-1 min-w-0">
                        <span className="font-semibold text-sm">
                          {item.player_name}
                        </span>
                        {item.opponent_team && (
                          <div className="flex items-center gap-1.5 mt-0.5">
                            {item.opponent_image && (
                              <img
                                src={item.opponent_image}
                                alt={item.opponent_team}
                                className="w-4 h-4 object-contain"
                              />
                            )}
                            <span className="text-xs" style={{ color: "var(--pw-text-muted)" }}>
                              {item.is_home ? "vs" : "@"} {item.opponent_team}
                              {item.game_date && (
                                <span className="ml-1" style={{ color: "var(--pw-text-muted)" }}>
                                  {new Date(item.game_date + "T00:00:00").toLocaleDateString("pt-PT", { day: "numeric", month: "short" })}
                                </span>
                              )}
                            </span>
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span
                          className="text-xs px-2 py-0.5 rounded font-medium"
                          style={{
                            backgroundColor: "var(--pw-badge-bg)",
                            color: "var(--pw-badge-text)",
                          }}
                        >
                          {item.stat_label}
                        </span>
                        <span className="text-sm" style={{ color: "var(--pw-text-secondary)" }}>{item.line}</span>
                        <span
                          className="text-xs font-bold px-2 py-0.5 rounded"
                          style={{
                            backgroundColor: item.selection === "over" ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
                            color: item.selection === "over" ? "var(--pw-success-text)" : "var(--pw-danger-text)",
                          }}
                        >
                          {item.selection === "over" ? "Over" : "Under"}
                        </span>
                      </div>
                      <span className="font-bold">{item.odds.toFixed(2)}</span>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Footer */}
            {items.length > 0 && !showSuccess && (
              <div
                className="px-5 py-4 space-y-4"
                style={{
                  backgroundColor: "var(--pw-surface-alt)",
                  borderTop: "1px solid var(--pw-border)",
                }}
              >
                {/* Combined Odds */}
                <div className="flex justify-between items-center">
                  <span className="text-sm" style={{ color: "var(--pw-text-secondary)" }}>Odds combinadas</span>
                  <span className="font-bold text-lg">{totalOdds.toFixed(2)}</span>
                </div>

                {/* Stake Input */}
                <div>
                  <label className="block text-xs mb-1 font-medium" style={{ color: "var(--pw-text-muted)" }}>Valor da aposta</label>
                  <div className="relative">
                    <span className="absolute left-3 top-1/2 -translate-y-1/2 font-medium" style={{ color: "var(--pw-text-muted)" }}>
                      &euro;
                    </span>
                    <input
                      type="number"
                      min="0"
                      step="0.5"
                      value={stake}
                      onChange={(e) => setStake(e.target.value)}
                      placeholder="0.00"
                      disabled={isProcessing}
                      className="w-full pl-8 pr-4 py-2.5 rounded-lg text-sm disabled:opacity-50"
                      style={{
                        backgroundColor: "var(--pw-input-bg)",
                        border: "1px solid var(--pw-input-border)",
                        color: "var(--pw-text)",
                        outline: "none",
                      }}
                      onFocus={(e) => (e.currentTarget.style.borderColor = "var(--pw-input-focus)")}
                      onBlur={(e) => (e.currentTarget.style.borderColor = "var(--pw-input-border)")}
                    />
                  </div>
                </div>

                {/* Potential Win */}
                {stakeNum > 0 && (
                  <div
                    className="flex justify-between items-center rounded-lg px-4 py-2.5"
                    style={{ backgroundColor: "var(--pw-success-bg)" }}
                  >
                    <span className="text-sm font-medium" style={{ color: "var(--pw-success-text)" }}>Ganho potencial</span>
                    <span className="font-bold text-lg" style={{ color: "var(--pw-success-text)" }}>
                      &euro;{potentialWin.toFixed(2)}
                    </span>
                  </div>
                )}

                {/* Action Buttons */}
                <div className="flex gap-3">
                  <button
                    onClick={clearSlip}
                    disabled={isProcessing}
                    className="flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg text-sm font-medium transition-colors disabled:opacity-50 cursor-pointer"
                    style={{
                      border: "1px solid var(--pw-border)",
                      color: "var(--pw-text-secondary)",
                    }}
                  >
                    <FiTrash2 className="w-4 h-4" />
                    Limpar
                  </button>
                  <button
                    onClick={handleBet}
                    disabled={stakeNum <= 0 || isProcessing}
                    className="flex-1 py-2.5 rounded-lg text-sm font-bold disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer"
                    style={{
                      backgroundColor: "var(--pw-accent)",
                      color: "var(--pw-accent-text)",
                    }}
                  >
                    {isProcessing ? "A processar..." : "Fazer Aposta"}
                  </button>
                </div>
              </div>
            )}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
