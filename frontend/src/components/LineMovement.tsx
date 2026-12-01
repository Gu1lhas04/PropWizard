import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { LineMovement, LinePoint } from "../api/types";

const fmtTime = (iso: string) =>
  new Date(iso).toLocaleString("pt-PT", { weekday: "short", hour: "2-digit", minute: "2-digit" });

/** Seta pequena com a linha de abertura, para a tabela de props. */
export function LineMoveBadge({ movement }: { movement?: LineMovement | null }) {
  if (!movement || movement.line_change === 0) return null;
  const up = movement.line_change > 0;
  return (
    <span
      className="inline-flex items-center gap-0.5 text-[11px] font-semibold whitespace-nowrap"
      style={{ color: "var(--pw-text-secondary)" }}
      title={`Abriu a ${movement.open_line} (${fmtTime(movement.opened_at)}); ${movement.changes} mudança(s) desde então`}
    >
      {up ? "▲" : "▼"} {up ? "+" : ""}{movement.line_change} desde {movement.open_line}
    </span>
  );
}

/** Seta da odd de agora face à da abertura (só quando a linha não mudou). */
export function OddsMoveArrow({ now, open, sameLine }: { now?: number | null; open?: number | null; sameLine: boolean }) {
  if (!sameLine || now == null || open == null || now === open) return null;
  const up = now > open;
  return (
    <span className="text-[10px] ml-0.5" style={{ color: "var(--pw-text-muted)" }} title={`Abriu a ${open.toFixed(2)}`}>
      {up ? "▲" : "▼"}
    </span>
  );
}

/** Gráfico da linha (em degraus) desde a abertura do mercado do próximo jogo. */
export function LineMovementChart({ history, movement }: { history: LinePoint[]; movement?: LineMovement | null }) {
  if (history.length < 2) return null;
  const data = history.map((p) => ({ ...p, t: new Date(p.at).getTime() }));
  return (
    <div className="mb-4">
      <p className="text-[11px] text-gray-400 mb-1">
        Movimento da linha
        {movement && (
          <> · abriu a <span className="font-semibold">{movement.open_line}</span> · {movement.changes} {movement.changes === 1 ? "mudança" : "mudanças"}</>
        )}
      </p>
      <ResponsiveContainer width="100%" height={110}>
        <LineChart data={data} margin={{ top: 5, right: 8, bottom: 0, left: -24 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--pw-border)" />
          <XAxis dataKey="t" type="number" domain={["dataMin", "dataMax"]} scale="time"
                 tickFormatter={(t) => new Date(t).toLocaleTimeString("pt-PT", { hour: "2-digit", minute: "2-digit" })}
                 tick={{ fontSize: 10, fill: "var(--pw-text-muted)" }} />
          <YAxis domain={["dataMin - 0.5", "dataMax + 0.5"]} allowDecimals tick={{ fontSize: 10, fill: "var(--pw-text-muted)" }} />
          <Tooltip
            labelFormatter={(t) => fmtTime(new Date(Number(t)).toISOString())}
            formatter={(_value, _name, item) => {
              const p = item.payload as LinePoint;
              return [`${p.line}  (O ${p.over_odds?.toFixed(2) ?? "-"} / U ${p.under_odds?.toFixed(2) ?? "-"})`, "Linha"];
            }}
            contentStyle={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)", fontSize: 12 }}
          />
          <Line type="stepAfter" dataKey="line" stroke="#3b82f6" strokeWidth={2} dot={{ r: 2 }} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
