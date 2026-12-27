import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { usePlayerHistory, useTeammates } from "../api/queries";
import type { Teammate } from "../api/types";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { CustomTooltip, TeamLogoTick } from "./player-stats/ChartParts";
import { STAT_OPTIONS, type StatOption } from "./player-stats/statOptions";
import { TeammateFilters } from "./player-stats/TeammateFilters";
import { DvpBadge } from "./DvpBadge";
import { OddsCompareTable } from "./OddsCompare";
import { BookLogo } from "./BookLogo";
import { LineMovementChart } from "./LineMovement";
import { EvBadge } from "./ProjectionBadge";
import { bestEv, projectionTitle } from "../lib/projection";
import { useNavigate } from "react-router-dom";
import { useUser } from "@/context/UserContext";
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
import { useBetSlip } from "@/context/BetSlipContext";
import { FiPlus, FiCheck } from "react-icons/fi";




interface PlayerStatsGraphProps {
  playerId: number;
  playerName?: string;
  playerImage?: string | null;
  refreshTrigger?: number;
  initialStat?: string;
}

export function PlayerStatsGraph({ playerId, playerName, playerImage, refreshTrigger = 0, initialStat }: PlayerStatsGraphProps) {
  const { isPremium } = useUser();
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
  const [withoutTeammates, setWithoutTeammates] = useState<Teammate[]>([]);
  const [withTeammates, setWithTeammates] = useState<Teammate[]>([]);

  const { data: teammates = [] } = useTeammates(playerId);
  const qc = useQueryClient();

  // Filtros de adversário/colegas com debounce de 300ms; o nº de jogos é imediato
  const filters = useDebouncedValue(
    { opponent, without: withoutTeammates.map(t => t.id), with: withTeammates.map(t => t.id) },
    300,
  );
  const { data = null, isFetching: loading, syncGaveUp } = usePlayerHistory(playerId, {
    limit: lastGames,
    opponent: filters.opponent,
    withoutTeammateIds: filters.without,
    withTeammateIds: filters.with,
    refreshTrigger,
  });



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
  const opponentDvp = selectedStat.market_key ? data?.opponent_dvp?.[selectedStat.market_key] : null;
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
    <div className={`space-y-3 md:space-y-4 md:mt-6 transition-opacity duration-200 ${loading ? "opacity-50 pointer-events-none" : "opacity-100"}`}>
      {/* Filters Bar */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-3 md:p-4">
        <div className="flex flex-wrap items-center gap-2 md:gap-4">
          {/* Stat Selector */}
          <div className="relative flex-grow basis-24 max-w-xs">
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
              className="w-full px-3 md:px-4 py-2 md:py-2.5 bg-white border border-gray-200 rounded-lg text-gray-900 font-bold text-sm appearance-none cursor-pointer focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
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
                className={`px-3 md:px-4 py-1.5 md:py-2 text-sm font-medium transition-colors ${lastGames === n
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
              className={`px-3 py-1.5 md:py-2 border rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${
                opponent === data.next_game.opponent_abbr
                  ? "bg-blue-600 border-blue-600 text-white"
                  : "bg-white border-gray-200 text-gray-700 hover:bg-gray-50"
              }`}
            >
              H2H
            </button>
          )}

          <DvpBadge info={opponentDvp} stat={selectedStat.label} />

          <TeammateFilters
            teammates={teammates}
            isPremium={isPremium}
            withoutTeammates={withoutTeammates}
            setWithoutTeammates={setWithoutTeammates}
            withTeammates={withTeammates}
            setWithTeammates={setWithTeammates}
          />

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
          {data?.fetching && !syncGaveUp ? (
            <>
              <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600 mb-4"></div>
              <h3 className="text-lg font-bold text-gray-900 mb-1">A sincronizar dados...</h3>
              <p className="text-gray-500 max-w-sm">
                A carregar o histórico de jogos pela primeira vez. Aguarda um momento.
              </p>
            </>
          ) : data?.fetching && syncGaveUp ? (
            <>
              <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mb-4 text-3xl">⚠️</div>
              <h3 className="text-lg font-bold text-gray-900 mb-1">A NBA está a demorar a responder</h3>
              <p className="text-gray-500 max-w-sm">
                Ainda não foi possível carregar o histórico deste jogador.
              </p>
              <button
                onClick={() => qc.resetQueries({ queryKey: ["player", String(playerId), "history"] })}
                className="mt-4 px-4 py-2 rounded-lg text-sm font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors"
              >
                Tentar novamente
              </button>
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
                    onClick={(data: unknown) => {
                      const gameId = (data as { game_id?: string } | undefined)?.game_id;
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
                    <p className="text-xs text-gray-500 mb-1 flex items-center justify-center gap-1">Over{propLine.over_book && <BookLogo name={propLine.over_book} size={14} />}</p>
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
                    <p className="text-xs text-gray-500 mb-1 flex items-center justify-center gap-1">Under{propLine.under_book && <BookLogo name={propLine.under_book} size={14} />}</p>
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
                {propLine.projection && (
                  <div className="mb-4 rounded-lg px-3 py-2 text-sm flex flex-wrap items-center gap-x-3 gap-y-1"
                       style={{ backgroundColor: "var(--pw-surface-alt)" }} title={projectionTitle(propLine.projection)}>
                    <span className="text-gray-500">Projeção</span>
                    <span className="font-bold">{propLine.projection.value}</span>
                    {propLine.projection.edge != null && (
                      <span className="text-xs font-semibold"
                            style={{ color: propLine.projection.edge >= 0 ? "var(--pw-green-text)" : "var(--pw-red-text)" }}>
                        {propLine.projection.edge > 0 ? "+" : ""}{propLine.projection.edge} vs linha
                      </span>
                    )}
                    {propLine.projection.p_over != null && (
                      <span className="text-xs text-gray-500">
                        P(over) {Math.round(propLine.projection.p_over * 100)}%
                      </span>
                    )}
                    {(() => { const ev = bestEv(propLine.projection); return ev ? <EvBadge side={ev.side} ev={ev.ev} /> : null; })()}
                  </div>
                )}
                <LineMovementChart history={propLine.history} movement={propLine.movement} />
                {propLine.offers.length > 0 && (
                  <div className="mb-4 -mx-2">
                    <p className="text-[11px] text-gray-400 px-2 mb-1">
                      Melhor odd em cada lado (na linha {propLine.line})
                    </p>
                    <OddsCompareTable offers={propLine.offers} line={propLine.line} />
                  </div>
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
                              game_datetime: data?.next_game?.game_datetime ?? null,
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
                              game_datetime: data?.next_game?.game_datetime ?? null,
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
