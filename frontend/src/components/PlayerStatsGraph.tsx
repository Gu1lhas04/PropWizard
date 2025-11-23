import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Cell
} from "recharts";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";

interface GameLog {
  game_id: string;
  game_date: string;
  matchup: string;
  wl: string;
  pts: number;
  ast: number;
  reb: number;
  stl: number;
  blk: number;
  tov: number;
  fg3m: number;
  pts_ast: number;
  pts_reb: number;
  ast_reb: number;
  pts_ast_reb: number;
  opponent_team_abbr: string | null;
}

interface PropLine {
  line: number;
  over_odds: number;
  under_odds: number;
  bookmaker: string;
}

interface StatsData {
  player_name: string;
  history: GameLog[];
  prop_lines: Record<string, PropLine>;
}

interface StatOption {
  key: keyof GameLog;
  label: string;
  color: string;
  market_key?: string;
}

const STAT_OPTIONS: StatOption[] = [
  { key: "pts", label: "PTS", color: "#3b82f6", market_key: "player_points" },
  { key: "ast", label: "AST", color: "#10b981", market_key: "player_assists" },
  { key: "reb", label: "REB", color: "#f59e0b", market_key: "player_rebounds" },
  { key: "fg3m", label: "3PM", color: "#8b5cf6", market_key: "player_threes" },
  { key: "stl", label: "STL", color: "#ef4444", market_key: "player_steals" },
  { key: "blk", label: "BLK", color: "#6366f1", market_key: "player_blocks" },
  { key: "pts_ast", label: "PTS+AST", color: "#ec4899", market_key: "player_points_assists" },
  { key: "pts_reb", label: "PTS+REB", color: "#14b8a6", market_key: "player_points_rebounds" },
  { key: "ast_reb", label: "REB+AST", color: "#f97316", market_key: "player_rebounds_assists" },
  { key: "pts_ast_reb", label: "PTS+AST+REB", color: "#a855f7", market_key: "player_points_rebounds_assists" },
];

// NBA Team logos mapping
const TEAM_LOGOS: Record<string, string> = {
  "ATL": "https://cdn.nba.com/logos/nba/1610612737/global/L/logo.svg",
  "BOS": "https://cdn.nba.com/logos/nba/1610612738/global/L/logo.svg",
  "BKN": "https://cdn.nba.com/logos/nba/1610612751/global/L/logo.svg",
  "CHA": "https://cdn.nba.com/logos/nba/1610612766/global/L/logo.svg",
  "CHI": "https://cdn.nba.com/logos/nba/1610612741/global/L/logo.svg",
  "CLE": "https://cdn.nba.com/logos/nba/1610612739/global/L/logo.svg",
  "DAL": "https://cdn.nba.com/logos/nba/1610612742/global/L/logo.svg",
  "DEN": "https://cdn.nba.com/logos/nba/1610612743/global/L/logo.svg",
  "DET": "https://cdn.nba.com/logos/nba/1610612765/global/L/logo.svg",
  "GSW": "https://cdn.nba.com/logos/nba/1610612744/global/L/logo.svg",
  "HOU": "https://cdn.nba.com/logos/nba/1610612745/global/L/logo.svg",
  "IND": "https://cdn.nba.com/logos/nba/1610612754/global/L/logo.svg",
  "LAC": "https://cdn.nba.com/logos/nba/1610612746/global/L/logo.svg",
  "LAL": "https://cdn.nba.com/logos/nba/1610612747/global/L/logo.svg",
  "MEM": "https://cdn.nba.com/logos/nba/1610612763/global/L/logo.svg",
  "MIA": "https://cdn.nba.com/logos/nba/1610612748/global/L/logo.svg",
  "MIL": "https://cdn.nba.com/logos/nba/1610612749/global/L/logo.svg",
  "MIN": "https://cdn.nba.com/logos/nba/1610612750/global/L/logo.svg",
  "NOP": "https://cdn.nba.com/logos/nba/1610612740/global/L/logo.svg",
  "NYK": "https://cdn.nba.com/logos/nba/1610612752/global/L/logo.svg",
  "OKC": "https://cdn.nba.com/logos/nba/1610612760/global/L/logo.svg",
  "ORL": "https://cdn.nba.com/logos/nba/1610612753/global/L/logo.svg",
  "PHI": "https://cdn.nba.com/logos/nba/1610612755/global/L/logo.svg",
  "PHX": "https://cdn.nba.com/logos/nba/1610612756/global/L/logo.svg",
  "POR": "https://cdn.nba.com/logos/nba/1610612757/global/L/logo.svg",
  "SAC": "https://cdn.nba.com/logos/nba/1610612758/global/L/logo.svg",
  "SAS": "https://cdn.nba.com/logos/nba/1610612759/global/L/logo.svg",
  "TOR": "https://cdn.nba.com/logos/nba/1610612761/global/L/logo.svg",
  "UTA": "https://cdn.nba.com/logos/nba/1610612762/global/L/logo.svg",
  "WAS": "https://cdn.nba.com/logos/nba/1610612764/global/L/logo.svg",
};

interface TeamLogoTickProps {
  x?: number;
  y?: number;
  payload?: { value: string };
}

const TeamLogoTick = ({ x, y, payload }: TeamLogoTickProps) => {
  if (!payload?.value || !TEAM_LOGOS[payload.value]) {
    return <text x={x} y={y} textAnchor="middle" fill="#666">{payload?.value || ''}</text>;
  }

  return (
    <g transform={`translate(${x},${y})`}>
      <image
        href={TEAM_LOGOS[payload.value]}
        x={-15}
        y={0}
        height={30}
        width={30}
      />
    </g>
  );
};

export function PlayerStatsGraph({ playerId }: { playerId: number }) {
  const [data, setData] = useState<StatsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedStat, setSelectedStat] = useState<StatOption>(STAT_OPTIONS[0]);
  const [customPropLine, setCustomPropLine] = useState<number | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        const res = await fetch(`http://localhost:8082/stats/player/${playerId}/history`);
        if (!res.ok) throw new Error();
        const json = await res.json();
        setData(json);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [playerId]);

  if (loading) {
    return (
      <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm mt-8">
        <p className="text-gray-500">Carregando histórico...</p>
      </div>
    );
  }

  if (!data || !data.history || data.history.length === 0) {
    return (
      <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm mt-8">
        <p className="text-gray-500">Sem dados disponíveis.</p>
      </div>
    );
  }

  const logs = [...data.history].reverse();
  const avg = logs.reduce((sum, log) => sum + (log[selectedStat.key] as number), 0) / logs.length;

  // Get prop line for current stat
  const propLine = selectedStat.market_key ? data.prop_lines[selectedStat.market_key] : null;

  return (
    <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm">
      {/* Header with title and stat buttons */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-6">
        {/* Stat selection dropdown */}
        <div className="relative w-full md:w-auto flex-grow max-w-2xl">
          <select
            value={selectedStat.key}
            onChange={(e) => {
              const selected = STAT_OPTIONS.find(opt => opt.key === e.target.value);
              if (selected) setSelectedStat(selected);
            }}
            className="w-full p-4 pl-5 pr-12 bg-white border border-gray-200 rounded-xl text-gray-900 font-bold text-lg shadow-sm hover:border-blue-500 focus:border-blue-500 focus:ring-4 focus:ring-blue-50/50 outline-none appearance-none cursor-pointer transition-all"
          >
            {STAT_OPTIONS.map((stat) => (
              <option key={stat.key} value={stat.key} className="py-2">
                {stat.label}
              </option>
            ))}
          </select>
          <div className="absolute inset-y-0 right-0 flex items-center px-4 pointer-events-none text-gray-400">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M19 9l-7 7-7-7" />
            </svg>
          </div>
        </div>

        {/* Stat Details & Average */}
        <div className="flex flex-wrap items-center gap-6 px-2">
          {/* Prop Line & Odds */}
          {propLine && (
            <>
              <div className="flex flex-col items-center group relative">
                <span className="text-xs text-gray-500 font-medium uppercase tracking-wider">Line</span>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setCustomPropLine((prev) => (prev ?? propLine.line) - 0.5)}
                    className="opacity-0 group-hover:opacity-100 transition-opacity w-6 h-6 flex items-center justify-center rounded bg-gray-100 hover:bg-gray-200 text-gray-700 font-bold"
                    title="Diminuir 0.5"
                  >
                    −
                  </button>
                  <span className="text-xl font-bold text-gray-900 min-w-[3rem] text-center">
                    {customPropLine ?? propLine.line}
                  </span>
                  <button
                    onClick={() => setCustomPropLine((prev) => (prev ?? propLine.line) + 0.5)}
                    className="opacity-0 group-hover:opacity-100 transition-opacity w-6 h-6 flex items-center justify-center rounded bg-gray-100 hover:bg-gray-200 text-gray-700 font-bold"
                    title="Aumentar 0.5"
                  >
                    +
                  </button>
                </div>
              </div>

              <div className="h-8 w-px bg-gray-200 hidden md:block"></div>

              <div className="flex flex-col items-center">
                <span className="text-xs text-gray-500 font-medium uppercase tracking-wider">Over</span>
                <span className="text-xl font-bold text-green-600">
                  {propLine.over_odds > 0
                    ? (1 + propLine.over_odds / 100).toFixed(2)
                    : (1 + 100 / Math.abs(propLine.over_odds)).toFixed(2)}
                </span>
              </div>

              <div className="flex flex-col items-center">
                <span className="text-xs text-gray-500 font-medium uppercase tracking-wider">Under</span>
                <span className="text-xl font-bold text-red-500">
                  {propLine.under_odds
                    ? (propLine.under_odds > 0
                      ? (1 + propLine.under_odds / 100).toFixed(2)
                      : (1 + 100 / Math.abs(propLine.under_odds)).toFixed(2))
                    : "-"}
                </span>
              </div>

              <div className="h-8 w-px bg-gray-200 hidden md:block"></div>
            </>
          )}

          {/* Average */}
          <div className="flex flex-col items-center">
            <span className="text-xs text-gray-500 font-medium uppercase tracking-wider">Avg</span>
            <span className="text-xl font-bold text-gray-900">{avg.toFixed(1)}</span>
          </div>
        </div>
      </div>

      {/* Bar Chart */}
      <div className="h-[300px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={logs} margin={{ top: 20, right: 10, bottom: 60, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" vertical={false} />
            <XAxis
              dataKey="opponent_team_abbr"
              tick={TeamLogoTick}
              interval={0}
              height={60}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
              stroke="#9ca3af"
              tick={{ fill: '#6b7280', fontSize: 12 }}
              tickLine={false}
              axisLine={false}
              domain={[0, 'auto']}
            />
            <Tooltip
              cursor={{ fill: '#f9fafb' }}
              contentStyle={{
                backgroundColor: "#fff",
                border: "none",
                borderRadius: "12px",
                boxShadow: "0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)",
                padding: "12px"
              }}
              labelFormatter={(value) => `vs ${value}`}
              formatter={(value: number) => [value, selectedStat.label]}
            />

            {/* Average line (Visual only, no label) */}
            <ReferenceLine
              y={avg}
              stroke="#9ca3af"
              strokeDasharray="5 5"
            />

            {/* Prop line */}
            {propLine && (
              <ReferenceLine
                y={customPropLine ?? propLine.line}
                stroke="#3b82f6"
                strokeWidth={2}
                strokeDasharray="3 3"
                label={{
                  value: `Line: ${customPropLine ?? propLine.line}`,
                  position: "insideTopLeft",
                  fill: "#3b82f6",
                  fontSize: 12,
                  fontWeight: "bold"
                }}
              />
            )}

            <Bar dataKey={selectedStat.key} radius={[6, 6, 6, 6]} barSize={50}>
              {logs.map((entry, index) => {
                const value = entry[selectedStat.key] as number;
                const lineValue = customPropLine ?? propLine?.line;

                let fillColor;
                if (lineValue !== undefined && lineValue !== null) {
                  fillColor = value >= lineValue ? "#10b981" : "#ef4444";
                } else {
                  fillColor = "#3b82f6"; // Blue if no line (custom or prop)
                }

                return (
                  <Cell
                    key={`cell-${index}`}
                    fill={fillColor}
                    opacity={1}
                  />
                );
              })}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Legend */}
      <div className="flex justify-center gap-6 mt-4 text-sm">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-green-500 rounded"></div>
          <span className="text-gray-600">Over (Acima)</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-red-500 rounded"></div>
          <span className="text-gray-600">Under (Abaixo)</span>
        </div>
      </div>
    </div>
  );
}
