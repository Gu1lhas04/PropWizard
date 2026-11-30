import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import type { GameLog } from "../../api/types";
import { TEAM_LOGOS, type StatOption } from "./statOptions";

interface TeamLogoTickProps {
  x?: number;
  y?: number;
  payload?: { value: string };
}

export const TeamLogoTick = ({ x, y, payload }: TeamLogoTickProps) => {
  const raw = payload?.value || '';
  const teamAbbr = raw.includes('_') ? raw.split('_').slice(1).join('_') : raw;

  if (!teamAbbr || !TEAM_LOGOS[teamAbbr]) {
    return <text x={x} y={y} textAnchor="middle" fill="#666">{teamAbbr}</text>;
  }

  return (
    <g transform={`translate(${x},${y})`}>
      <image
        href={TEAM_LOGOS[teamAbbr]}
        x={-15}
        y={0}
        height={30}
        width={30}
      />
    </g>
  );
};

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ payload: GameLog; value: number }>;
  selectedStat: StatOption;
  propLineValue?: number | null;
}

export const CustomTooltip = ({ active, payload, selectedStat, propLineValue }: CustomTooltipProps) => {
  if (!active || !payload || !payload.length) return null;

  const entry = payload[0].payload;
  const value = payload[0].value;
  const isOver = propLineValue != null ? value >= propLineValue : null;

  const gameDate = (() => {
    try {
      return entry.game_date ? format(new Date(entry.game_date), "dd MMM yyyy", { locale: ptBR }) : "";
    } catch {
      return entry.game_date;
    }
  })();

  return (
    <div className="rounded-xl shadow-lg p-3 min-w-[160px]" style={{ backgroundColor: "var(--pw-tooltip-bg)", border: "1px solid var(--pw-tooltip-border)", color: "var(--pw-text)" }}>
      <p className="text-xs mb-1" style={{ color: "var(--pw-text-muted)" }}>{gameDate}</p>
      <p className="font-semibold text-sm mb-2" style={{ color: "var(--pw-text)" }}>
        {entry.matchup} — <span style={{ color: entry.wl === "W" ? "var(--pw-success-text)" : "var(--pw-danger-text)" }}>{entry.wl}</span>
      </p>
      <div className="flex items-center justify-between mb-1">
        <span className="text-sm" style={{ color: "var(--pw-text-secondary)" }}>{selectedStat.label}</span>
        <span className="font-bold text-lg" style={{ color: isOver === null ? "var(--pw-accent)" : isOver ? "var(--pw-success-text)" : "var(--pw-danger-text)" }}>
          {value}
        </span>
      </div>
      {entry.min != null && (
        <div className="flex items-center justify-between pt-1 border-t" style={{ borderColor: "var(--pw-tooltip-border)" }}>
          <span className="text-xs" style={{ color: "var(--pw-text-muted)" }}>MIN</span>
          <span className="text-xs font-semibold" style={{ color: "#f59e0b" }}>{entry.min.toFixed(1)}</span>
        </div>
      )}
    </div>
  );
};
