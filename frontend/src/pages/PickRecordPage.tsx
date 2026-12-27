import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FiArrowLeft, FiCheckCircle } from "react-icons/fi";
import { usePickRecord } from "../api/queries";
import type { PickGroup, PickOut } from "../api/types";
import { BookLogo } from "../components/BookLogo";

type Period = "7d" | "30d" | "all";
type Kind = "hit" | "ev" | "all";
const KINDS: { value: Kind; label: string; text: string }[] = [
  { value: "hit", label: "80%+ acerto", text: "As que a página de Props recomenda: 80%+ de acerto nos últimos 10 jogos." },
  { value: "ev", label: "+EV", text: "As que a projeção própria dava como valor esperado de +3% ou mais à melhor odd." },
  { value: "all", label: "Todas", text: "As duas juntas." },
];
const PERIODS: { value: Period; label: string }[] = [
  { value: "7d", label: "7 dias" },
  { value: "30d", label: "30 dias" },
  { value: "all", label: "Sempre" },
];
const card = "rounded-xl border p-5";
const cardStyle = { backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" };
const good = (v: number) => (v >= 0 ? "var(--pw-green-text)" : "var(--pw-red-text)");
const pct = (v: number) => `${Math.round(v * 100)}%`;
const units = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(2)} u`;

function Stat({ label, value, color, hint }: { label: string; value: string; color?: string; hint?: string }) {
  return (
    <div className={card} style={cardStyle} title={hint}>
      <p className="text-xs uppercase tracking-wide mb-1" style={{ color: "var(--pw-text-muted)" }}>{label}</p>
      <p className="text-2xl font-black tabular-nums" style={{ color: color ?? "var(--pw-text)" }}>{value}</p>
    </div>
  );
}

function Groups({ title, rows }: { title: string; rows: PickGroup[] }) {
  if (rows.length === 0) return null;
  return (
    <div className={card} style={cardStyle}>
      <p className="font-semibold mb-3" style={{ color: "var(--pw-text)" }}>{title}</p>
      <table className="w-full text-sm" style={{ color: "var(--pw-text)" }}>
        <tbody>
          {rows.map((g) => (
            <tr key={g.key} style={{ borderTop: "1px solid var(--pw-border)" }}>
              <td className="py-2 font-medium">{g.key === "OVER" ? "Over" : g.key === "UNDER" ? "Under" : g.key}</td>
              <td className="py-2 text-right tabular-nums" style={{ color: "var(--pw-text-secondary)" }}>{g.won}/{g.picks}</td>
              <td className="py-2 text-right tabular-nums font-semibold">{pct(g.hit_rate)}</td>
              <td className="py-2 text-right tabular-nums font-semibold" style={{ color: good(g.units) }}>{units(g.units)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const RESULT = {
  WON: { label: "Ganhou", color: "var(--pw-green-text)", bg: "var(--pw-green-soft)" },
  LOST: { label: "Perdeu", color: "var(--pw-red-text)", bg: "var(--pw-red-soft)" },
  PUSH: { label: "Empate", color: "var(--pw-text-muted)", bg: "var(--pw-surface-alt)" },
  VOID: { label: "Não jogou", color: "var(--pw-text-muted)", bg: "var(--pw-surface-alt)" },
} as const;

function PickRow({ p }: { p: PickOut }) {
  const r = RESULT[(p.result ?? "VOID") as keyof typeof RESULT] ?? RESULT.VOID;
  const date = p.game_time ? new Date(p.game_time).toLocaleDateString("pt-PT", { day: "2-digit", month: "2-digit" }) : "";
  return (
    <tr style={{ borderTop: "1px solid var(--pw-border)" }}>
      <td className="py-2.5 pl-1 text-xs tabular-nums" style={{ color: "var(--pw-text-muted)" }}>{date}</td>
      <td className="py-2.5">
        <p className="font-semibold">{p.player_name}</p>
        <p className="text-xs" style={{ color: "var(--pw-text-muted)" }}>{p.opponent ? `vs ${p.opponent}` : ""}</p>
      </td>
      <td className="py-2.5">
        <span style={{ color: p.side === "OVER" ? "var(--pw-green-text)" : "var(--pw-red-text)" }} className="font-semibold">
          {p.side === "OVER" ? "Over" : "Under"} {p.line}
        </span>{" "}
        <span className="text-xs" style={{ color: "var(--pw-text-muted)" }}>
          {p.stat_label} · {pct(p.hit_rate)}{p.projection != null && ` · proj. ${p.projection}`}
        </span>
        {p.ev != null && p.ev >= 0.03 && (
          <span className="ml-1 text-[10px] font-bold px-1.5 py-0.5 rounded"
                style={{ backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)" }}>
            +EV {Math.round(p.ev * 100)}%
          </span>
        )}
      </td>
      <td className="py-2.5 text-right tabular-nums">
        {p.odds ? <span className="inline-flex items-center gap-1">{p.odds.toFixed(2)}{p.book && <BookLogo name={p.book} size={14} />}</span> : "-"}
      </td>
      <td className="py-2.5 text-center tabular-nums font-semibold">{p.actual ?? "-"}</td>
      <td className="py-2.5 pr-1 text-right">
        <span className="text-xs font-bold px-2 py-0.5 rounded-full" style={{ color: r.color, backgroundColor: r.bg }}>{r.label}</span>
      </td>
    </tr>
  );
}

export default function PickRecordPage() {
  const navigate = useNavigate();
  const [period, setPeriod] = useState<Period>("30d");
  const [kind, setKind] = useState<Kind>("hit");
  const { data, isLoading } = usePickRecord(period, kind);
  const s = data?.summary;

  return (
    <div className="p-4 md:p-6 max-w-5xl mx-auto">
      <button onClick={() => navigate("/props-analysis")} className="text-sm mb-3 inline-flex items-center gap-1" style={{ color: "var(--pw-accent)" }}>
        <FiArrowLeft /> Props
      </button>
      <div className="mb-6 flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold mb-1 flex items-center gap-3" style={{ color: "var(--pw-text)" }}><FiCheckCircle /> Historial das recomendações</h1>
          <p className="max-w-2xl" style={{ color: "var(--pw-text-secondary)" }}>
            As props com 80%+ de acerto nos últimos 10 jogos e as +EV da projeção ficam guardadas antes do jogo, com a linha, a melhor
            odd e a projeção desse momento, e são corrigidas depois. Sem escolher o que mostrar.
          </p>
        </div>
        <div className="flex rounded-lg overflow-hidden border text-sm shrink-0" style={{ borderColor: "var(--pw-border)" }}>
          {PERIODS.map((p) => (
            <button key={p.value} onClick={() => setPeriod(p.value)} className="px-3 py-1.5 font-medium"
                    style={period === p.value ? { backgroundColor: "var(--pw-accent)", color: "#fff" } : { color: "var(--pw-text-secondary)" }}>
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <div className="mb-4">
        <div className="inline-flex rounded-lg overflow-hidden border text-sm" style={{ borderColor: "var(--pw-border)" }}>
          {KINDS.map((k) => (
            <button key={k.value} onClick={() => setKind(k.value)} className="px-3 py-1.5 font-medium"
                    style={kind === k.value ? { backgroundColor: "var(--pw-accent)", color: "#fff" } : { color: "var(--pw-text-secondary)" }}>
              {k.label}
            </button>
          ))}
        </div>
        <p className="text-xs mt-2" style={{ color: "var(--pw-text-muted)" }}>{KINDS.find((k) => k.value === kind)?.text}</p>
      </div>

      {isLoading || !data || !s ? (
        <div className={card} style={cardStyle}><div className="h-6 w-48 rounded animate-pulse" style={{ backgroundColor: "var(--pw-surface-alt)" }} /></div>
      ) : s.picks === 0 ? (
        <div className={card} style={cardStyle}>
          <p style={{ color: "var(--pw-text-secondary)" }}>
            Ainda não há recomendações corrigidas neste período.
            {data.pending > 0 && ` Há ${data.pending} à espera do fim dos jogos.`}
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <Stat label="Taxa de acerto" value={pct(s.hit_rate)} hint={`${s.won} de ${s.picks}`} />
            <Stat label="Recomendações" value={`${s.won}/${s.picks}`} hint="Ganhas / decididas (anuladas e empates não contam)" />
            <Stat label="Lucro" value={units(s.units)} color={good(s.units)} hint="Apostando 1 unidade em cada, à odd guardada" />
            <Stat label="ROI" value={`${s.roi > 0 ? "+" : ""}${s.roi.toFixed(1)}%`} color={good(s.roi)}
                  hint={s.avg_odds ? `Odd média ${s.avg_odds.toFixed(2)}` : undefined} />
          </div>

          {data.by_criteria.length > 1 && (
            <div className="mb-6">
              <Groups title="80%+ acerto vs +EV (todas as recomendações do período)" rows={data.by_criteria} />
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            <Groups title="Por mercado" rows={data.by_market} />
            <Groups title="Over / Under" rows={data.by_side} />
            <Groups title="Por taxa de acerto" rows={data.by_hit_rate} />
          </div>

          <div className={card} style={cardStyle}>
            <div className="flex items-baseline justify-between mb-2">
              <p className="font-semibold" style={{ color: "var(--pw-text)" }}>Últimas recomendações</p>
              {data.pending > 0 && <p className="text-xs" style={{ color: "var(--pw-text-muted)" }}>{data.pending} à espera do fim do jogo</p>}
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm min-w-[560px]" style={{ color: "var(--pw-text)" }}>
                <thead>
                  <tr className="text-xs uppercase" style={{ color: "var(--pw-text-muted)" }}>
                    <th className="py-2 pl-1 text-left">Dia</th>
                    <th className="py-2 text-left">Jogador</th>
                    <th className="py-2 text-left">Recomendação</th>
                    <th className="py-2 text-right">Odd</th>
                    <th className="py-2 text-center">Fez</th>
                    <th className="py-2 pr-1 text-right">Resultado</th>
                  </tr>
                </thead>
                <tbody>{data.recent.map((p, i) => <PickRow key={i} p={p} />)}</tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
