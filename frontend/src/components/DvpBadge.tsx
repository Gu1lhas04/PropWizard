import type { DvpInfo } from "../api/types";

/**
 * Lugar do adversário no ranking do que concede à posição do jogador.
 * 1º–5º (mais concede, favorável ao OVER) a verde; últimos 5 a vermelho.
 */
export function DvpBadge({ info, stat }: { info?: DvpInfo | null; stat: string }) {
  if (!info) return null;
  const style = info.rank <= 5
    ? { backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)" }
    : info.rank > info.total - 5
      ? { backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }
      : { backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-secondary)" };
  return (
    <span
      className="inline-flex items-center gap-1 whitespace-nowrap text-[11px] font-semibold px-2 py-0.5 rounded-full"
      style={style}
      title={`${info.opponent_abbr} concede ${info.value} ${stat}/jogo a ${info.position} — ${info.rank}º de ${info.total} (1º = mais concede)`}
    >
      {info.opponent_abbr} {info.rank}º {stat} a {info.position}
    </span>
  );
}
