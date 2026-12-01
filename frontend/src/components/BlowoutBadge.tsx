import type { BlowoutInfo } from "../api/types";

/**
 * Aviso de goleada na prop: só aparece com risco MÉDIO ou ALTO. Mostra também
 * os minutos do jogador em goleadas vs nos outros jogos, quando há amostra.
 */
export function BlowoutBadge({ info }: { info?: BlowoutInfo | null }) {
  if (!info || info.risk_label === "BAIXO") return null;
  const high = info.risk_label === "ALTO";
  const mins = info.minutes_blowout != null && info.minutes_normal != null
    ? ` · ${Math.round(info.minutes_blowout)} vs ${Math.round(info.minutes_normal)} min`
    : "";
  const title = [
    `Risco de goleada ${info.risk_label.toLowerCase()} (${info.risk_pct}%).`,
    info.minutes_blowout != null && info.minutes_normal != null
      ? `Em ${info.blowout_games} goleadas esta época jogou ${info.minutes_blowout} min, contra ${info.minutes_normal} min nos outros jogos.`
      : "Ainda há poucas goleadas desta época para comparar os minutos.",
  ].join(" ");
  return (
    <span
      className="inline-flex items-center whitespace-nowrap text-[11px] font-semibold px-2 py-0.5 rounded-full"
      style={high
        ? { backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }
        : { backgroundColor: "var(--pw-yellow-soft, var(--pw-surface-alt))", color: "var(--pw-yellow-text, var(--pw-text-secondary))" }}
      title={title}
    >
      Goleada {Math.round(info.risk_pct)}%{mins}
    </span>
  );
}
