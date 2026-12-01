import type { Projection } from "../api/types";

const EV_MIN = 0.03; // abaixo de +3% não vale a pena destacar

/** Lado com valor esperado positivo (à melhor odd), se houver. */
export function bestEv(p?: Projection | null): { side: "Over" | "Under"; ev: number } | null {
  if (!p) return null;
  const over = p.ev_over ?? -1;
  const under = p.ev_under ?? -1;
  const best = over >= under ? { side: "Over" as const, ev: over } : { side: "Under" as const, ev: under };
  return best.ev >= EV_MIN ? best : null;
}

export function projectionTitle(p: Projection): string {
  const opp = p.opp_factor === 1 ? "adversário neutro" : `adversário ${p.opp_factor > 1 ? "+" : ""}${Math.round((p.opp_factor - 1) * 100)}%`;
  const prob = p.p_over != null ? ` · P(over) ${Math.round(p.p_over * 100)}% · P(under) ${Math.round((p.p_under ?? 0) * 100)}%` : "";
  return `Projeção ${p.value}: ${p.minutes} min previstos, ${opp}${prob}`;
}

