import { API_URL } from "../lib/api";
import { useEffect, useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { useUser } from "@/context/UserContext";
import { FiLock } from "react-icons/fi";
import {
  ComposedChart,
  Bar,
  Line,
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
import { useBetSlip } from "@/context/BetSlipContext";
import { FiPlus, FiCheck } from "react-icons/fi";

interface GameLog {
  game_id: string;
  game_date: string;
  matchup: string;
  wl: string;
  min: number | null;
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
}

interface NextGame {
  opponent_team: string | null;
  opponent_image: string | null;
  game_date: string | null;
  is_home: boolean | null;
}

interface StatsData {
  player_name: string;
  history: GameLog[];
  prop_lines?: Record<string, PropLine>;
  opponents?: string[];
  next_game?: any;
  tracking_stats?: any;
  fetching?: boolean;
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

const CustomTooltip = ({ active, payload, selectedStat, propLineValue }: any) => {
  if (!active || !payload || !payload.length) return null;

  const entry = payload[0].payload as GameLog;
  const value = payload[0].value as number;
  const isOver = propLineValue != null ? value >= propLineValue : null;

  const gameDate = (() => {
    try {
      return format(new Date(entry.game_date), "dd MMM yyyy", { locale: ptBR });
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

interface PlayerStatsGraphProps {
  playerId: number;
  playerName?: string;
  playerImage?: string | null;
  refreshTrigger?: number;
  initialStat?: string;
}

export function PlayerStatsGraph({ playerId, playerName, playerImage, refreshTrigger = 0, initialStat }: PlayerStatsGraphProps) {
  const { isPremium } = useUser();
  const [data, setData] = useState<StatsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedStat, setSelectedStat] = useState<StatOption>(() => {
    if (initialStat) {
      const found = STAT_OPTIONS.find(s => s.market_key === initialStat || s.key === initialStat || s.label === initialStat);
      if (found) return found;
    }
    return STAT_OPTIONS[0];
  });
  const [customPropLine, setCustomPropLine] = useState<number | null>(null);
  const [customOverOdds, setCustomOverOdds] = useState<number | null>(null);
  const [customUnderOdds, setCustomUnderOdds] = useState<number | null>(null);
  const [lastGames, setLastGames] = useState(10);
  const [opponent, setOpponent] = useState("");
  const { addItem, removeItem, isInSlip } = useBetSlip();
  const navigate = useNavigate();
  const [teammates, setTeammates] = useState<any[]>([]);
  const [withoutTeammates, setWithoutTeammates] = useState<any[]>([]);
  const [withTeammates, setWithTeammates] = useState<any[]>([]);
  const [isWithoutDropdownOpen, setIsWithoutDropdownOpen] = useState(false);
  const [isWithDropdownOpen, setIsWithDropdownOpen] = useState(false);
  const [fetchRetries, setFetchRetries] = useState(0);
  // Keep old name as alias so nothing breaks below
  const selectedTeammates = withoutTeammates;
  const setSelectedTeammates = setWithoutTeammates;
  const isTeammateDropdownOpen = isWithoutDropdownOpen;
  const setIsTeammateDropdownOpen = setIsWithoutDropdownOpen;

  useEffect(() => {
    const controller = new AbortController();
    async function fetchTeammates() {
      try {
        const res = await fetch(`${API_URL}/players/${playerId}/teammates`, { signal: controller.signal });
        if (res.ok) {
          const data = await res.json();
          setTeammates(data);
        }
      } catch (e) {
        if ((e as Error).name !== "AbortError") console.error("Error fetching teammates:", e);
      }
    }
    fetchTeammates();
    return () => controller.abort();
  }, [playerId]);

  // Reset selected teammates and data when player changes
  useEffect(() => {
    setWithoutTeammates([]);
    setWithTeammates([]);
    setData(null);
    setLoading(true);
    setFetchRetries(0);
  }, [playerId]);

  const isFilterChange = useRef(false);

  useEffect(() => {
    isFilterChange.current = true;
  }, [opponent, withoutTeammates, withTeammates]);

  useEffect(() => {
    const controller = new AbortController();
    // Debounce apenas quando filtros mudam; carregamento inicial é imediato
    const debounceMs = isFilterChange.current ? 300 : 0;
    isFilterChange.current = false;

    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        let url = `${API_URL}/stats/player/${playerId}/history?limit=${lastGames}`;
        if (opponent) url += `&opponent=${opponent}`;
        withoutTeammates.forEach(t => { url += `&without_teammate_ids=${t.id}`; });
        withTeammates.forEach(t => { url += `&with_teammate_ids=${t.id}`; });
        const res = await fetch(url, { signal: controller.signal });
        if (!res.ok) throw new Error();
        const json = await res.json();
        setData(json);
        // Se o backend ainda está a buscar dados (sem registo no DB), agenda retry
        if (json.fetching && (!json.history || json.history.length === 0) && fetchRetries < 3) {
          setFetchRetries(prev => prev + 1);
        }
      } catch (err) {
        if ((err as Error).name !== "AbortError") console.error(err);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }, debounceMs);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [playerId, lastGames, opponent, withoutTeammates, withTeammates, refreshTrigger, fetchRetries]);



  const toggleTeammate = (teammate: any) => {
    if (selectedTeammates.find(t => t.id === teammate.id)) {
      setSelectedTeammates(prev => prev.filter(t => t.id !== teammate.id));
    } else {
      setSelectedTeammates(prev => [...prev, teammate]);
    }
    setIsTeammateDropdownOpen(false);
  };

  const removeTeammate = (id: number) => {
    setSelectedTeammates(prev => prev.filter(t => t.id !== id));
  };


  if (loading && !data) {
    return (
      <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm mt-6 flex justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  // Calculations (only if we have data)
  const logs = data?.history ? [...data.history].reverse().map((log, i) => ({
    ...log,
    _xKey: `${i}_${log.opponent_team_abbr || 'UNK'}`,
  })) : [];

  const avg = logs.length > 0 ? logs.reduce((sum, log) => sum + (log[selectedStat.key] as number), 0) / logs.length : 0;

  const propLine = data?.prop_lines && selectedStat.market_key ? data.prop_lines[selectedStat.market_key] : null;
  const lineValue = customPropLine ?? propLine?.line;

  // Hit rate calculations
  const overCount = lineValue != null ? logs.filter(l => (l[selectedStat.key] as number) >= lineValue).length : 0;
  const underCount = lineValue != null ? logs.filter(l => (l[selectedStat.key] as number) < lineValue).length : 0;
  const overPct = logs.length > 0 ? (overCount / logs.length * 100) : 0;
  const underPct = logs.length > 0 ? (underCount / logs.length * 100) : 0;

  // Max and min values
  const values = logs.map(l => l[selectedStat.key] as number);
  const maxVal = values.length > 0 ? Math.max(...values) : 0;
  const minVal = values.length > 0 ? Math.min(...values) : 0;

  return (
    <div className={`space-y-4 mt-6 transition-opacity duration-200 ${loading ? "opacity-50 pointer-events-none" : "opacity-100"}`}>
      {/* Filters Bar */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-4">
        <div className="flex flex-wrap items-center gap-4">
          {/* Stat Selector */}
          <div className="relative flex-grow max-w-xs">
            <select
              value={selectedStat.key}
              onChange={(e) => {
                const selected = STAT_OPTIONS.find(opt => opt.key === e.target.value);
                if (selected) {
                  setSelectedStat(selected);
                  setCustomPropLine(null);
                  setCustomOverOdds(null);
                  setCustomUnderOdds(null);
                }
              }}
              className="w-full px-4 py-2.5 bg-white border border-gray-200 rounded-lg text-gray-900 font-bold text-sm appearance-none cursor-pointer focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              {STAT_OPTIONS.map((stat) => (
                <option key={stat.key} value={stat.key}>{stat.label}</option>
              ))}
            </select>
          </div>

          {/* Last X Games */}
          <div className="flex rounded-lg overflow-hidden border border-gray-200">
            {[10, 20, 30].map((n) => (
              <button
                key={n}
                onClick={() => setLastGames(n)}
                className={`px-4 py-2 text-sm font-medium transition-colors ${lastGames === n
                  ? "bg-blue-600 text-white"
                  : "bg-white text-gray-600 hover:bg-gray-50"
                  }`}
              >
                L{n}
              </button>
            ))}
          </div>

          {/* H2H — next opponent toggle */}
          {data?.next_game?.opponent_abbr && (
            <button
              onClick={() => setOpponent(prev =>
                prev === data.next_game!.opponent_abbr ? "" : data.next_game!.opponent_abbr!
              )}
              className={`px-3 py-2 border rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${
                opponent === data.next_game.opponent_abbr
                  ? "bg-blue-600 border-blue-600 text-white"
                  : "bg-white border-gray-200 text-gray-700 hover:bg-gray-50"
              }`}
            >
              H2H
            </button>
          )}

          {/* Teammate filters: SEM e COM */}
          <div className="flex items-center gap-2">
            {!isPremium ? (
              <button
                onClick={() => navigate("/premium")}
                className="px-3 py-2 border rounded-lg text-sm font-medium flex items-center gap-1.5 opacity-60 hover:opacity-100 transition-opacity"
                style={{ borderColor: "var(--pw-border)", color: "var(--pw-text-muted)" }}
              >
                <FiLock size={13} />
                Filtro colegas
              </button>
            ) : (
            <>
            {/* SEM colega */}
            <div className="relative">
              <button
                onClick={() => { setIsWithoutDropdownOpen(!isWithoutDropdownOpen); setIsWithDropdownOpen(false); }}
                className={`px-3 py-2 border rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${withoutTeammates.length > 0 ? 'bg-red-50 border-red-200 text-red-700' : 'bg-white border-gray-200 text-gray-700 hover:bg-gray-50'}`}
              >
                {withoutTeammates.length > 0 ? `Sem (${withoutTeammates.length})` : 'Sem Colega'}
                <span className="text-xs">▼</span>
              </button>

              {isWithoutDropdownOpen && (
                <div className="absolute top-full mt-2 w-72 bg-white border border-gray-200 rounded-xl shadow-xl z-50 max-h-80 overflow-y-auto left-0">
                  <div className="p-3 sticky top-0 bg-white border-b border-gray-100 mb-1 z-10">
                    <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Jogos SEM:</p>
                  </div>
                  {teammates.map(t => {
                    const isSelected = selectedTeammates.some(st => st.id === t.id);

                    // Status color
                    let statusColor = "bg-gray-400"; // Default/Available
                    let statusText = "";

                    if (t.status === "out") {
                      statusColor = "bg-red-500";
                      statusText = "OUT";
                    } else if (t.status === "questionable") {
                      statusColor = "bg-orange-500";
                      statusText = "GTD";
                    } else if (t.status === "doubtful") {
                      statusColor = "bg-orange-600";
                      statusText = "DBT";
                    } else if (t.status === "probable") {
                      statusColor = "bg-yellow-500";
                      statusText = "PROB";
                    } else if (t.status === "confirmed" || t.is_starter) {
                      statusColor = "bg-green-500";
                    }

                    return (
                      <div
                        key={t.id}
                        onClick={() => toggleTeammate(t)}
                        className={`flex items-center gap-3 p-3 cursor-pointer hover:bg-gray-50 transition-colors border-b border-gray-50 last:border-0 ${isSelected ? 'bg-red-50' : ''}`}
                      >
                        {/* Avatar */}
                        <div className="relative w-10 h-10 rounded-full bg-gray-200 overflow-hidden flex-shrink-0 border border-gray-100">
                          {t.image ? (
                            <img src={t.image} alt={t.name} className="w-full h-full object-cover" />
                          ) : (
                            <div className="w-full h-full flex items-center justify-center text-xs text-gray-500 font-bold">{t.name.substring(0, 2)}</div>
                          )}
                        </div>

                        {/* Info */}
                        <div className="flex-1">
                          <p className={`text-sm font-bold ${isSelected ? 'text-red-700' : 'text-gray-900'}`}>{t.name}</p>
                          <div className="flex items-center gap-2 mt-0.5">
                            <span className={`w-2 h-2 rounded-full ${statusColor}`}></span>
                            <span className="text-xs text-gray-500 font-bold">{statusText || (t.status === 'confirmed' ? 'Available' : (t.status || 'Unknown'))}</span>
                          </div>                 </div>

                        {isSelected && <span className="text-red-500 font-bold text-lg">✓</span>}
                      </div>
                    );
                  })}
                  {teammates.length === 0 && (
                    <div className="p-4 text-center text-sm text-gray-500">Sem dados de colegas.</div>
                  )}
                </div>
              )}
            </div>

            {/* COM colega */}
            <div className="relative">
              <button
                onClick={() => { setIsWithDropdownOpen(!isWithDropdownOpen); setIsWithoutDropdownOpen(false); }}
                className={`px-3 py-2 border rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${withTeammates.length > 0 ? 'bg-green-50 border-green-200 text-green-700' : 'bg-white border-gray-200 text-gray-700 hover:bg-gray-50'}`}
              >
                {withTeammates.length > 0 ? `Com (${withTeammates.length})` : 'Com Colega'}
                <span className="text-xs">▼</span>
              </button>

              {isWithDropdownOpen && (
                <div className="absolute top-full mt-2 w-72 bg-white border border-gray-200 rounded-xl shadow-xl z-50 max-h-80 overflow-y-auto left-0">
                  <div className="p-3 sticky top-0 bg-white border-b border-gray-100 mb-1 z-10">
                    <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Jogos COM:</p>
                  </div>
                  {teammates.map(t => {
                    const isSelected = withTeammates.some(st => st.id === t.id);
                    let statusColor = "bg-gray-400";
                    if (t.status === "out") statusColor = "bg-red-500";
                    else if (t.status === "questionable") statusColor = "bg-orange-500";
                    else if (t.status === "confirmed" || t.is_starter) statusColor = "bg-green-500";
                    return (
                      <div
                        key={t.id}
                        onClick={() => {
                          setWithTeammates(prev =>
                            prev.find(x => x.id === t.id) ? prev.filter(x => x.id !== t.id) : [...prev, t]
                          );
                          setIsWithDropdownOpen(false);
                        }}
                        className={`flex items-center gap-3 p-3 cursor-pointer hover:bg-gray-50 transition-colors border-b border-gray-50 last:border-0 ${isSelected ? 'bg-green-50' : ''}`}
                      >
                        <div className="relative w-10 h-10 rounded-full bg-gray-200 overflow-hidden flex-shrink-0 border border-gray-100">
                          {t.image
                            ? <img src={t.image} alt={t.name} className="w-full h-full object-cover" />
                            : <div className="w-full h-full flex items-center justify-center text-xs text-gray-500 font-bold">{t.name.substring(0, 2)}</div>}
                        </div>
                        <div className="flex-1">
                          <p className={`text-sm font-bold ${isSelected ? 'text-green-700' : 'text-gray-900'}`}>{t.name}</p>
                          <div className="flex items-center gap-2 mt-0.5">
                            <span className={`w-2 h-2 rounded-full ${statusColor}`}></span>
                            <span className="text-xs text-gray-500">{t.position || ""}</span>
                          </div>
                        </div>
                        {isSelected && <span className="text-green-500 font-bold text-lg">✓</span>}
                      </div>
                    );
                  })}
                  {teammates.length === 0 && (
                    <div className="p-4 text-center text-sm text-gray-500">Sem dados de colegas.</div>
                  )}
                </div>
              )}
            </div>

            {/* Avatar chips para "Sem" e "Com" */}
            <div className="flex items-center gap-1">
              {withoutTeammates.map(t => (
                <div key={`wo-${t.id}`} className="relative group w-9 h-9 rounded-full border-2 border-red-300 bg-gray-200 overflow-hidden shadow-sm">
                  {t.image ? <img src={t.image} alt={t.name} className="w-full h-full object-cover" /> : <div className="w-full h-full flex items-center justify-center text-[10px] font-bold text-gray-500">{t.name.substring(0, 2)}</div>}
                  <button onClick={() => setWithoutTeammates(prev => prev.filter(x => x.id !== t.id))} className="absolute inset-0 flex items-center justify-center bg-red-500/80 text-white text-[10px] font-bold opacity-0 group-hover:opacity-100 transition-opacity rounded-full">✕</button>
                </div>
              ))}
              {withTeammates.map(t => (
                <div key={`w-${t.id}`} className="relative group w-9 h-9 rounded-full border-2 border-green-400 bg-gray-200 overflow-hidden shadow-sm">
                  {t.image ? <img src={t.image} alt={t.name} className="w-full h-full object-cover" /> : <div className="w-full h-full flex items-center justify-center text-[10px] font-bold text-gray-500">{t.name.substring(0, 2)}</div>}
                  <button onClick={() => setWithTeammates(prev => prev.filter(x => x.id !== t.id))} className="absolute inset-0 flex items-center justify-center bg-red-500/80 text-white text-[10px] font-bold opacity-0 group-hover:opacity-100 transition-opacity rounded-full">✕</button>
                </div>
              ))}
            </div>

            {/* Overlay to close dropdowns */}
            {(isWithoutDropdownOpen || isWithDropdownOpen) && (
              <div className="fixed inset-0 z-40" onClick={() => { setIsWithoutDropdownOpen(false); setIsWithDropdownOpen(false); }} />
            )}
            </>
            )}
          </div>

          {/* Prop Line Controls */}
          {propLine && (
            <div className="flex items-center gap-2 ml-auto">
              <span className="text-xs text-gray-500 uppercase font-medium">Line</span>
              <button
                onClick={() => setCustomPropLine((prev) => Math.round(((prev ?? propLine.line) - 1) * 10) / 10)}
                className="w-7 h-7 flex items-center justify-center rounded bg-gray-100 hover:bg-gray-200 text-gray-700 font-bold text-sm"
              >
                -
              </button>
              <span className="text-lg font-bold text-gray-900 min-w-[3rem] text-center">
                {lineValue != null ? (lineValue % 1 === 0 ? `${lineValue}.0` : lineValue) : ""}
              </span>
              <button
                onClick={() => setCustomPropLine((prev) => Math.round(((prev ?? propLine.line) + 1) * 10) / 10)}
                className="w-7 h-7 flex items-center justify-center rounded bg-gray-100 hover:bg-gray-200 text-gray-700 font-bold text-sm"
              >
                +
              </button>
            </div>
          )}
        </div>
      </div>

      {(!data || !data.history || data.history.length === 0) ? (
        <div className="bg-white p-12 rounded-xl border border-gray-200 shadow-sm flex flex-col items-center justify-center text-center mt-6">
          {data?.fetching && fetchRetries < 3 ? (
            <>
              <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600 mb-4"></div>
              <h3 className="text-lg font-bold text-gray-900 mb-1">A sincronizar dados...</h3>
              <p className="text-gray-500 max-w-sm">
                A carregar o histórico de jogos pela primeira vez. Aguarda um momento.
              </p>
            </>
          ) : data?.fetching && fetchRetries >= 3 ? (
            <>
              <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mb-4 text-3xl">⚠️</div>
              <h3 className="text-lg font-bold text-gray-900 mb-1">Sem ligação à NBA API</h3>
              <p className="text-gray-500 max-w-sm">
                Não foi possível carregar os dados. Tenta novamente mais tarde.
              </p>
            </>
          ) : (
            <>
              <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mb-4 text-3xl">🤷‍♂️</div>
              <h3 className="text-lg font-bold text-gray-900 mb-1">Sem dados disponíveis</h3>
              <p className="text-gray-500 max-w-sm">
                Não foram encontrados jogos para este jogador com os filtros selecionados. Tente remover alguns filtros.
              </p>
            </>
          )}
        </div>
      ) : (
        /* Main Content: Chart + Sidebar */
        <div className="flex flex-col lg:flex-row gap-4">
          {/* Chart */}
          <div className="flex-1 bg-white rounded-xl border border-gray-200 shadow-sm p-6">
            <div className="h-[420px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={logs} margin={{ top: 20, right: 40, bottom: 60, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--pw-chart-grid)" vertical={false} />
                  <XAxis
                    dataKey="_xKey"
                    tick={TeamLogoTick}
                    interval={0}
                    height={60}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    yAxisId="stat"
                    stroke="var(--pw-text-muted)"
                    tick={{ fill: 'var(--pw-text-muted)', fontSize: 12 }}
                    tickLine={false}
                    axisLine={false}
                    domain={[0, 'auto']}
                  />
                  <YAxis
                    yAxisId="min"
                    orientation="right"
                    stroke="#f59e0b"
                    tick={{ fill: '#f59e0b', fontSize: 11 }}
                    tickLine={false}
                    axisLine={false}
                    domain={[0, 48]}
                    tickCount={5}
                    width={32}
                  />
                  <Tooltip
                    cursor={{ fill: 'var(--pw-hover)', cursor: 'pointer' }}
                    content={<CustomTooltip selectedStat={selectedStat} propLineValue={lineValue} />}
                  />

                  <ReferenceLine yAxisId="stat" y={avg} stroke="#9ca3af" strokeDasharray="5 5" />

                  {lineValue != null && (
                    <ReferenceLine
                      yAxisId="stat"
                      y={lineValue}
                      stroke="#3b82f6"
                      strokeWidth={2}
                      strokeDasharray="3 3"
                      label={{
                        value: `Line: ${lineValue}`,
                        position: "insideTopLeft",
                        fill: "#3b82f6",
                        fontSize: 12,
                        fontWeight: "bold"
                      }}
                    />
                  )}

                  <Bar
                    yAxisId="stat"
                    dataKey={selectedStat.key}
                    radius={[6, 6, 6, 6]}
                    barSize={50}
                    cursor="pointer"
                    onClick={(data: any) => {
                      const gameId = data?.game_id;
                      if (gameId) navigate(`/game/${gameId}?s=3`);
                    }}
                  >
                    {logs.map((entry, index) => {
                      const value = entry[selectedStat.key] as number;
                      let fillColor;
                      if (lineValue !== undefined && lineValue !== null) {
                        fillColor = value >= lineValue ? "#10b981" : "#ef4444";
                      } else {
                        fillColor = "#3b82f6";
                      }
                      return <Cell key={`cell-${index}`} fill={fillColor} opacity={1} />;
                    })}
                  </Bar>

                  <Line
                    yAxisId="min"
                    type="monotone"
                    dataKey="min"
                    stroke="#f59e0b"
                    strokeWidth={2}
                    dot={{ r: 3, fill: "#f59e0b", strokeWidth: 0 }}
                    activeDot={{ r: 5, fill: "#f59e0b" }}
                    connectNulls
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>

            {/* Legend */}
            <div className="flex justify-center gap-6 mt-2 text-sm flex-wrap">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-green-500 rounded-sm"></div>
                <span className="text-gray-500">Over</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-red-500 rounded-sm"></div>
                <span className="text-gray-500">Under</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-0.5 bg-gray-400"></div>
                <span className="text-gray-500">Media</span>
              </div>
              {lineValue != null && (
                <div className="flex items-center gap-2">
                  <div className="w-3 h-0.5 bg-blue-500"></div>
                  <span className="text-gray-500">Line</span>
                </div>
              )}
              <div className="flex items-center gap-2">
                <div className="w-3 h-0.5 bg-amber-400"></div>
                <span className="text-gray-500">MIN</span>
              </div>
            </div>
          </div>

          {/* Sidebar Stats */}
          <div className="w-full lg:w-64 space-y-4">
            {/* Average Card */}
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
              <p className="text-xs text-gray-500 uppercase font-medium tracking-wider mb-1">Media {selectedStat.label}</p>
              <p className="text-3xl font-bold text-gray-900">{avg.toFixed(1)}</p>
              <div className="flex gap-4 mt-3 text-sm">
                <div>
                  <span className="text-gray-500">Max</span>
                  <span className="ml-1 font-bold text-gray-800">{maxVal}</span>
                </div>
                <div>
                  <span className="text-gray-500">Min</span>
                  <span className="ml-1 font-bold text-gray-800">{minVal}</span>
                </div>
              </div>
            </div>

            {/* Over/Under Hit Rate */}
            {lineValue != null && (
              <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
                <p className="text-xs text-gray-500 uppercase font-medium tracking-wider mb-3">Hit Rate (Line {lineValue})</p>

                {/* Over */}
                <div className="mb-4">
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-sm font-medium text-green-600">Over</span>
                    <span className="text-sm font-bold text-green-600">{overPct.toFixed(0)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2.5">
                    <div className="bg-green-500 h-2.5 rounded-full transition-all" style={{ width: `${overPct}%` }}></div>
                  </div>
                  <p className="text-xs text-gray-400 mt-1">{overCount}/{logs.length} jogos</p>
                </div>

                {/* Under */}
                <div>
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-sm font-medium text-red-500">Under</span>
                    <span className="text-sm font-bold text-red-500">{underPct.toFixed(0)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2.5">
                    <div className="bg-red-500 h-2.5 rounded-full transition-all" style={{ width: `${underPct}%` }}></div>
                  </div>
                  <p className="text-xs text-gray-400 mt-1">{underCount}/{logs.length} jogos</p>
                </div>
              </div>
            )}

            {/* Odds */}
            {propLine && selectedStat.market_key && (
              <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
                <p className="text-xs text-gray-500 uppercase font-medium tracking-wider mb-3">Odds</p>
                <div className="flex justify-between mb-4">
                  <div className="text-center">
                    <p className="text-xs text-gray-500 mb-1">Over</p>
                    <input
                      type="number"
                      step="0.01"
                      min="1"
                      value={customOverOdds ?? propLine.over_odds ?? ""}
                      onChange={(e) => {
                        const val = parseFloat(e.target.value);
                        setCustomOverOdds(isNaN(val) ? null : val);
                      }}
                      className="text-xl font-bold text-green-600 w-20 text-center bg-transparent border-b-2 border-green-200 focus:border-green-500 focus:outline-none"
                    />
                  </div>
                  <div className="w-px bg-gray-200"></div>
                  <div className="text-center">
                    <p className="text-xs text-gray-500 mb-1">Under</p>
                    <input
                      type="number"
                      step="0.01"
                      min="1"
                      value={customUnderOdds ?? propLine.under_odds ?? ""}
                      onChange={(e) => {
                        const val = parseFloat(e.target.value);
                        setCustomUnderOdds(isNaN(val) ? null : val);
                      }}
                      className="text-xl font-bold text-red-500 w-20 text-center bg-transparent border-b-2 border-red-200 focus:border-red-500 focus:outline-none"
                    />
                  </div>
                </div>
                {(customOverOdds !== null || customUnderOdds !== null) && (
                  <button
                    onClick={() => { setCustomOverOdds(null); setCustomUnderOdds(null); }}
                    className="w-full text-xs text-gray-400 hover:text-gray-600 mb-3 text-center"
                  >
                    ↺ Restaurar odds originais
                  </button>
                )}
                {/* Bet Slip Buttons */}
                <div className="flex gap-2">
                  {propLine.over_odds && (() => {
                    const overId = `${playerId}_${selectedStat.market_key}_over`;
                    const inSlip = isInSlip(overId);
                    const effectiveOverOdds = customOverOdds ?? propLine.over_odds;
                    return (
                      <button
                        onClick={() => {
                          if (inSlip) {
                            removeItem(overId);
                          } else {
                            addItem({
                              id: overId,
                              player_id: playerId,
                              player_name: playerName || data?.player_name || "Jogador",
                              player_image: playerImage ?? null,
                              stat_label: selectedStat.label,
                              market_key: selectedStat.market_key!,
                              line: lineValue ?? propLine.line,
                              selection: "over",
                              odds: effectiveOverOdds,
                              opponent_team: data?.next_game?.opponent_team ?? null,
                              opponent_team_id: data?.next_game?.opponent_team_id ?? null,
                              opponent_image: data?.next_game?.opponent_image ?? null,
                              game_date: data?.next_game?.game_date ?? null,
                              game_id: data?.next_game?.game_id ?? null,
                              is_home: data?.next_game?.is_home ?? null,
                            });
                          }
                        }}
                        className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-bold transition-all ${inSlip
                          ? "bg-green-600 text-white shadow-sm"
                          : "bg-green-50 text-green-700 border border-green-200 hover:bg-green-100"
                          }`}
                      >
                        {inSlip ? <FiCheck className="w-4 h-4" /> : <FiPlus className="w-4 h-4" />}
                        Over
                      </button>
                    );
                  })()}
                  {propLine.under_odds && (() => {
                    const underId = `${playerId}_${selectedStat.market_key}_under`;
                    const inSlip = isInSlip(underId);
                    const effectiveUnderOdds = customUnderOdds ?? propLine.under_odds;
                    return (
                      <button
                        onClick={() => {
                          if (inSlip) {
                            removeItem(underId);
                          } else {
                            addItem({
                              id: underId,
                              player_id: playerId,
                              player_name: playerName || data?.player_name || "Jogador",
                              player_image: playerImage ?? null,
                              stat_label: selectedStat.label,
                              market_key: selectedStat.market_key!,
                              line: lineValue ?? propLine.line,
                              selection: "under",
                              odds: effectiveUnderOdds,
                              opponent_team: data?.next_game?.opponent_team ?? null,
                              opponent_team_id: data?.next_game?.opponent_team_id ?? null,
                              opponent_image: data?.next_game?.opponent_image ?? null,
                              game_date: data?.next_game?.game_date ?? null,
                              game_id: data?.next_game?.game_id ?? null,
                              is_home: data?.next_game?.is_home ?? null,
                            });
                          }
                        }}
                        className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-bold transition-all ${inSlip
                          ? "bg-red-600 text-white shadow-sm"
                          : "bg-red-50 text-red-700 border border-red-200 hover:bg-red-100"
                          }`}
                      >
                        {inSlip ? <FiCheck className="w-4 h-4" /> : <FiPlus className="w-4 h-4" />}
                        Under
                      </button>
                    );
                  })()}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
