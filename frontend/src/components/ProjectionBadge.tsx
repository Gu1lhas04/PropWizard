import type { Projection } from "../api/types";
import { bestEv, projectionTitle } from "../lib/projection";

/** Projeção, diferença para a linha e, se houver, o lado com valor (+EV). */
export function ProjectionCell({ projection }: { projection?: Projection | null }) {
  if (!projection) return <span style={{ color: "var(--pw-text-muted)" }}>-</span>;
  const ev = bestEv(projection);
  const edge = projection.edge;
  return (
    <div className="flex flex-col items-center gap-0.5" title={projectionTitle(projection)}>
      <span className="font-semibold" style={{ color: "var(--pw-text)" }}>{projection.value}</span>
      {edge != null && (
        <span className="text-[11px] font-semibold tabular-nums"
              style={{ color: edge > 0 ? "var(--pw-green-text)" : edge < 0 ? "var(--pw-red-text)" : "var(--pw-text-muted)" }}>
          {edge > 0 ? "+" : ""}{edge}
        </span>
      )}
      {ev && <EvBadge side={ev.side} ev={ev.ev} />}
    </div>
  );
}

export function EvBadge({ side, ev }: { side: string; ev: number }) {
  return (
    <span
      className="text-[10px] font-bold px-1.5 py-0.5 rounded whitespace-nowrap"
      style={{ backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)" }}
      title={`Valor esperado de ${side} à melhor odd: +${Math.round(ev * 100)}% por unidade apostada`}
    >
      +EV {side} {Math.round(ev * 100)}%
    </span>
  );
}
